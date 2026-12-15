import json
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import requests

BASE_URL = "https://etesty.md.gov.cz"
SCRIPT_DIR = Path(__file__).resolve().parent
INPUT_JSON = SCRIPT_DIR / "questions_clean.json" if (SCRIPT_DIR / "questions_clean.json").exists() else SCRIPT_DIR / "outputt.json"
OUTPUT_JSON = SCRIPT_DIR / "questions_clean.json"
MEDIA_DIR = SCRIPT_DIR.parent / "public" / "media"

MEDIA_DIR.mkdir(parents=True, exist_ok=True)

session = requests.Session()
session.headers.update({
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
})

def get_area_ids() -> list[str]:
    """Vytáhne všechna ID tematických okruhů (/ro/DLArea/Index?id=...) z webu."""
    ids = {"99"}
    for path in ["/", "/ro/DLArea/Index?id=99"]:
        try:
            resp = session.get(f"{BASE_URL}{path}", timeout=20)
            resp.raise_for_status()
            found = re.findall(r"/ro/DLArea/Index\?id=(\d+)", resp.text, re.IGNORECASE)
            ids.update(found)
        except Exception as e:
            print(f"[WARN] Nepodařilo se načíst {path}: {e}")
    return sorted(ids, key=int)

def extract_questions_from_html(html: str) -> list[dict]:
    """Vytáhne JSON pole otázek vložené ve stránce nového portálu."""
    decoder = json.JSONDecoder()
    questions = []
    # Hledáme začátky objektů obsahujících "questionCode":"RP..."
    for match in re.finditer(r'\{\s*"id"\s*:\s*\d+\s*,\s*"questionCode"\s*:\s*"RP', html):
        start = match.start()
        try:
            obj, _ = decoder.raw_decode(html, start)
            if isinstance(obj, dict) and "questionCode" in obj:
                questions.append(obj)
        except json.JSONDecodeError:
            continue
    return questions

def build_new_media_map() -> dict[str, list[str]]:
    """Projde všechny okruhy a namapuje ID otázky (bez 'RP') na seznam mediaUrl."""
    area_ids = get_area_ids()
    print(f"Nalezeno {len(area_ids)} tematických okruhů: {', '.join(area_ids)}")

    media_map: dict[str, list[str]] = {}
    total_scraped = 0

    for area_id in area_ids:
        url = f"{BASE_URL}/ro/DLArea/Index?id={area_id}"
        try:
            resp = session.get(url, timeout=25)
            resp.raise_for_status()
            q_list = extract_questions_from_html(resp.text)
            total_scraped += len(q_list)

            for q in q_list:
                raw_code = str(q.get("questionCode", "")).strip()
                clean_id = raw_code[2:] if raw_code.upper().startswith("RP") else raw_code

                urls: list[str] = []
                # 1. Hlavní obrázek/video otázky
                q_media = q.get("mediaContent")
                if isinstance(q_media, dict) and q_media.get("mediaUrl"):
                    urls.append(q_media["mediaUrl"])

                # 2. Obrázky/značky u odpovědí (seřazené podle sortOrder)
                answers = sorted(q.get("questionAnswers") or [], key=lambda a: a.get("sortOrder", 0))
                for ans in answers:
                    a_media = ans.get("mediaContent")
                    if isinstance(a_media, dict) and a_media.get("mediaUrl"):
                        urls.append(a_media["mediaUrl"])

                if urls:
                    media_map[clean_id] = urls

            print(f"  -> Okruh {area_id}: načteno {len(q_list)} otázek (s médii celkem: {len(media_map)})")
        except Exception as e:
            print(f"[ERR] Okruh {area_id}: {e}")

    print(f"Celkem zpracováno {total_scraped} záznamů z okruhů, unikátních otázek s médii: {len(media_map)}")
    return media_map

def download_media_file(safe_id: str, idx: int, media_url: str) -> tuple[str, int, str | None, str | None]:
    # Resume kontrola: pokud už soubor leží v public/media, nestahujeme znovu
    existing = list(MEDIA_DIR.glob(f"{safe_id}_{idx}.*"))
    if existing:
        return safe_id, idx, f"/media/{existing[0].name}", None

    # Normalizace dvojitých lomítek (např. "/binary_content_storage//Q_W_223.mp4")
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

def main():
    media_map = build_new_media_map()

    with open(INPUT_JSON, "r", encoding="utf-8") as f:
        data = json.load(f)

    tasks = []
    matched_questions = 0

    for q_id, q_data in data.items():
        safe_id = q_id.strip()
        resources = q_data.get("resources", [])
        if not resources:
            continue

        # Hledáme shodu v novém portálu (přesně nebo bez úvodních nul)
        new_urls = media_map.get(safe_id) or media_map.get(safe_id.lstrip("0"))
        if not new_urls:
            continue

        matched_questions += 1
        for idx, res in enumerate(resources):
            if res.get("localPath"):
                continue  # Už staženo z Wayback Machine
            if idx < len(new_urls):
                tasks.append((safe_id, idx, new_urls[idx]))

    print(f"\nSpárováno {matched_questions} otázek. Stahuji {len(tasks)} chybějících médií z {BASE_URL}...")

    with ThreadPoolExecutor(max_workers=8) as executor:
        futures = [executor.submit(download_media_file, q_id, idx, url) for q_id, idx, url in tasks]
        done_count = 0
        err_count = 0

        for future in as_completed(futures):
            safe_id, idx, local_path, err = future.result()
            done_count += 1
            if local_path:
                data[safe_id]["resources"][idx]["localPath"] = local_path
                if done_count % 50 == 0:
                    print(f"[PROGRES] {done_count}/{len(tasks)} (poslední: {local_path})")
            elif err:
                err_count += 1
                print(f"[ERR] {safe_id}_{idx}: {err}")

    with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    total_local = sum(
        1 for q in data.values() for r in q.get("resources", []) if r.get("localPath")
    )
    print(f"\nHotovo! Nově staženo: {done_count - err_count}, Chyby: {err_count}")
    print(f"Celkem máš nyní lokálně stažených médií: {total_local}/427")

if __name__ == "__main__":
    main()