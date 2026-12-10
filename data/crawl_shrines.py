import json
import re
import time
from pathlib import Path
from urllib.parse import urljoin
import requests
from bs4 import BeautifulSoup

# 크롤링할 사당 모음 인덱스 페이지
INDEX_URL = "https://tenshield.tistory.com/3281"
BASE_URL = "https://tenshield.tistory.com"

# 수집할 최대 사당 개수 (테스트용으로 30개 설정, 필요 시 50~100으로 늘리세요)
MAX_SHRINES = 30

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )
}


def get_soup(url: str) -> BeautifulSoup:
    response = requests.get(url, headers=HEADERS, timeout=10)
    response.raise_for_status()
    return BeautifulSoup(response.text, "html.parser")


def extract_shrine_links(index_url: str) -> list[dict]:
    """인덱스 페이지에서 'OO의 사당' 링크 목록을 추출합니다."""
    soup = get_soup(index_url)
    article = soup.select_one(".entry-content, .tt_article_useless_p_margin, article")
    if not article:
        article = soup

    links = []
    seen_urls = set()

    for a_tag in article.find_all("a", href=True):
        title_text = a_tag.get_text(strip=True)
        href = a_tag["href"].strip()

        # '사당'이라는 단어가 포함된 내부 게시글 링크 필터링
        if "사당" in title_text and len(title_text) <= 40:
            full_url = urljoin(BASE_URL, href)
            if full_url.startswith(BASE_URL) and full_url != index_url and full_url not in seen_urls:
                seen_urls.add(full_url)
                links.append({"title": title_text, "url": full_url})

    return links


def extract_shrine_detail(url: str, fallback_title: str) -> dict | None:
    """개별 사당 공략 페이지에서 제목과 본문 텍스트를 추출합니다."""
    try:
        soup = get_soup(url)
    except Exception as e:
        print(f"[오류] 페이지 요청 실패 ({url}): {e}")
        return None

    # 게시글 제목 추출
    title_el = soup.select_one("h1.title, h2.title, .title-article, .entry-title, title")
    raw_title = title_el.get_text(strip=True) if title_el else fallback_title
    # 블로그 이름 등 불필요한 꼬리말 정리
    clean_title = raw_title.split("-")[0].strip() if "-" in raw_title else raw_title
    if "사당" not in clean_title:
        clean_title = fallback_title

    # 본문 영역 추출
    content_el = soup.select_one(".tt_article_useless_p_margin, .entry-content, .contents_style")
    if not content_el:
        return None

    # 불필요한 태그(스크립트, 스타일, 광고, 관련글 등) 제거
    for unwanted in content_el.select("script, style, .another_category, .container_postbtn, figure"):
        unwanted.decompose()

    # 줄바꿈 기준으로 텍스트 추출 및 공백 정리
    lines = [line.strip() for line in content_el.get_text(separator="\n").splitlines()]
    lines = [re.sub(r"\s+", " ", line) for line in lines if line]
    content_text = "\n".join(lines)

    # 내용이 너무 짧은 경우 제외
    if len(content_text) < 50:
        return None

    return {
        "title": clean_title,
        "content": content_text,
        "url": url,
    }


def main():
    print(f"1. 사당 목록 수집 시작: {INDEX_URL}")
    shrine_links = extract_shrine_links(INDEX_URL)
    print(f"-> 총 {len(shrine_links)}개의 사당 링크를 발견했습니다. (상위 {MAX_SHRINES}개 수집 진행)\n")

    documents = []
    for idx, item in enumerate(shrine_links[:MAX_SHRINES], start=1):
        print(f"[{idx}/{min(len(shrine_links), MAX_SHRINES)}] 수집 중: {item['title']} ({item['url']})")
        detail = extract_shrine_detail(item["url"], item["title"])

        if detail:
            doc = {
                "id": f"shrine-{idx:03d}",
                "title": detail["title"],
                "content": detail["content"],
                "category": "사당 공략",
                "source": "젤다의 전설 왕국의 눈물 공략 블로그",
                "source_type": "web",
                "url": detail["url"],
                "keywords": [detail["title"], "왕국의 눈물", "사당 공략"],
            }
            documents.append(doc)

        # 서버 부하 방지를 위한 짧은 대기
        time.sleep(0.5)

    # 현재 파일(data/crawl_shrines.py)과 같은 폴더의 sample_doc.json에 저장
    output_path = Path(__file__).parent / "sample_doc.json"
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(documents, f, ensure_ascii=False, indent=2)

    print(f"\n완료! 총 {len(documents)}개의 사당 데이터가 '{output_path}'에 저장되었습니다.")


if __name__ == "__main__":
    main()