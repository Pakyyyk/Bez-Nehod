import json
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import requests

BASE_URL = "https://etesty.md.gov.cz"
SCRIPT_DIR = Path(__file__).resolve().parent
DUMP_JSON = SCRIPT_DIR / "new_etesty_dump.json"
CLEAN_JSON = SCRIPT_DIR / "questions_clean.json"
MEDIA_DIR = SCRIPT_DIR.parent / "public" / "media"

MEDIA_DIR.mkdir(parents=True, exist_ok=True)

session = requests.Session()
session.headers.update({
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
})


def load_question_ids(dump_path: Path) -> list[str]:
    """Načte seznam ID otázek z new_etesty_dump.json (podporuje int, str i dict)."""
    raw = json.loads(dump_path.read_text(encoding="utf-8"))
    ids: list[str] = []

    if isinstance(raw, dict):
        iterable = raw.values()
    elif isinstance(raw, list):
        iterable = raw
    else:
        return ids

    for item in iterable:
        if isinstance(item, (int, str)):
            val = str(item).strip()
            if val:
                ids.append(val)
        elif isinstance(item, dict):
            val = str(item.get("questionCode") or item.get("id") or "").strip()
            if val:
                ids.append(val[2:] if val.upper().startswith("RP") else val)

    return ids


def probe_question_endpoint(q_id: str) -> list[str]:
    """Zkusí najít mediaUrl pro dané ID otázky z možných endpointů portálu."""
    candidates = [
        f"{BASE_URL}/ro/DLQuestion/GetQuestion/{q_id}",
        f"{BASE_URL}/ro/DLQuestion/Detail/{q_id}",
        f"{BASE_URL}/ro/DLArea/GetQuestion/{q_id}",
    ]
    urls: list[str] = []

    for url in candidates:
        try:
            resp = session.get(url, timeout=10)
            if resp.status_code != 200:
                continue

            # Pokus o JSON odpověď
            try:
                data = resp.json()
                text = json.dumps(data)
            except ValueError:
                text = resp.text

            found = re.findall(r"/binary_content_storage/[^\"'\\s<>]+", text)
            for m in found:
                clean_m = "/" + "/".join(p for p in m.split("/") if p)
                if clean_m not in urls:
                    urls.append(clean_m)

            if urls:
                return urls
        except requests.RequestException:
            continue

    return urls


def download_media_file(safe_id: str, idx: int, media_url: str) -> tuple[str, int, str | None, str | None]:
    """Stáhne jeden mediální soubor do public/media/ s podporou resume."""
    existing = list(MEDIA_DIR.glob(f"{safe_id}_{idx}.*"))
    if existing:
        return safe_id, idx, f"/media/{existing[0].name}", None

    clean_path = "/" + "/".join(p for p in media_url.split("/") if p)
    full_url = f"{BASE_URL}{clean_path}"

    try:
        resp = session.get(full_url, timeout=25)
        resp.raise_for_status()
        ext = Path(clean_path).suffix or ".jpg"
        filename = f"{safe_id}_{idx}{ext}"
        (MEDIA_DIR / filename).write_bytes(resp.content)
        return safe_id, idx, f"/media/{filename}", None
    except Exception as e:
        return safe_id, idx, None, f"{full_url} -> {e}"


def main() -> None:
    if not DUMP_JSON.exists():
        print(f"[ERR] Chybí {DUMP_JSON}")
        return
    if not CLEAN_JSON.exists():
        print(f"[ERR] Chybí {CLEAN_JSON}")
        return

    dump_ids = load_question_ids(DUMP_JSON)
    clean_data = json.loads(CLEAN_JSON.read_text(encoding="utf-8"))
    print(f"Načteno {len(dump_ids)} ID z dumpu, v questions_clean.json je {len(clean_data)} otázek.")

    # Najdeme otázky v questions_clean.json, které mají resources bez localPath
    missing_targets: list[tuple[str, int]] = []
    for q_id, q_data in clean_data.items():
        safe_id = str(q_id).strip()
        for idx, res in enumerate(q_data.get("resources") or []):
            if not res.get("localPath"):
                missing_targets.append((safe_id, idx))

    unique_q_ids = sorted({q_id for q_id, _ in missing_targets})
    print(f"Chybí lokální média u {len(missing_targets)} položek napříč {len(unique_q_ids)} otázkami.")

    if not unique_q_ids:
        print("Všechna média už mají localPath.")
        return

    # Nejdřív ověříme dostupnost endpointů na prvním ID z dumpu
    sample_id = dump_ids[0] if dump_ids else unique_q_ids[0]
    sample_urls = probe_question_endpoint(sample_id)
    print(f"Test endpointů na ID {sample_id}: nalezeno {len(sample_urls)} médií.")

    # Zjistíme mediaUrl pro otázky s chybějícími médii
    q_media_urls: dict[str, list[str]] = {}
    with ThreadPoolExecutor(max_workers=8) as pool:
        future_to_id = {pool.submit(probe_question_endpoint, q_id): q_id for q_id in unique_q_ids}
        for fut in as_completed(future_to_id):
            q_id = future_to_id[fut]
            urls = fut.result()
            if urls:
                q_media_urls[q_id] = urls

    download_tasks: list[tuple[str, int, str]] = []
    for safe_id, idx in missing_targets:
        urls = q_media_urls.get(safe_id) or q_media_urls.get(safe_id.lstrip("0")) or []
        if idx < len(urls):
            download_tasks.append((safe_id, idx, urls[idx]))

    print(f"Připraveno ke stažení: {len(download_tasks)} souborů.")

    downloaded = 0
    errors = 0
    with ThreadPoolExecutor(max_workers=8) as pool:
        futures = [pool.submit(download_file_wrapper if False else download_media_file, q_id, idx, url) for q_id, idx, url in download_tasks]
        for fut in as_completed(futures):
            safe_id, idx, local_path, err = fut.result()
            if local_path:
                clean_data[safe_id]["resources"][idx]["localPath"] = local_path
                downloaded += 1
            elif err:
                errors += 1
                print(f"[ERR] {safe_id}_{idx}: {err}")

    CLEAN_JSON.write_text(json.dumps(clean_data, ensure_ascii=False, indent=2), encoding="utf-8")
    total_local = sum(
        1 for q in clean_data.values() for r in q.get("resources", []) if r.get("localPath")
    )
    print(f"Hotovo! Nově staženo: {downloaded}, Chyby: {errors}")
    print(f"Celkem lokálně stažených médií: {total_local}/427")


if __name__ == "__main__":
    main()