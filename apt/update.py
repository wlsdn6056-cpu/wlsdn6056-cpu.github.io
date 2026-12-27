"""성복동 아파트 매매 실거래가를 국토교통부 API에서 받아 apt/data.json 으로 저장합니다.
인증키는 환경변수 MOLIT_KEY(GitHub Secrets)로만 받습니다. 키나 요청 주소는 절대 출력하지 않습니다."""
import datetime as dt, json, os, sys, time, urllib.error, urllib.parse, urllib.request
import xml.etree.ElementTree as ET

URL = os.environ.get("MOLIT_URL", "https://apis.data.go.kr/1613000/RTMSDataSvcAptTradeDev/getRTMSDataSvcAptTradeDev")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data.json")
GU, DONG, MONTHS, ROWS = "41465", "성복동", 60, 1000
TODAY = dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).date()
WAIT = float(os.environ.get("MOLIT_WAIT", "5"))


class Stop(Exception):
    pass


def call(key, month, page):
    q = urllib.parse.urlencode({"serviceKey": key, "LAWD_CD": GU, "DEAL_YMD": month, "pageNo": page, "numOfRows": ROWS})
    why = ""
    for n in range(5):
        if n:
            time.sleep(WAIT * n)
        try:
            with urllib.request.urlopen(urllib.request.Request(URL + "?" + q, headers={"User-Agent": "Mozilla/5.0"}), timeout=40) as r:
                root = ET.fromstring(r.read())
        except urllib.error.HTTPError as e:
            if e.code in (401, 403):
                raise Stop(f"인증키가 거절됐어요(HTTP {e.code}). 키가 맞는지, 이 API에 활용신청이 됐는지 확인하세요.") from None
            why = f"HTTP {e.code}"
            continue
        except Exception as e:  # 오류 문구에는 주소(키 포함)가 들어갈 수 있어 종류만 남깁니다
            why = type(e).__name__
            continue
        code = (root.findtext(".//resultCode") or root.findtext(".//returnReasonCode") or "").strip()
        if code.strip("0") == "" and code:
            return root
        if code in ("20", "22", "30", "31", "32"):
            raise Stop({"22": "오늘 호출 한도를 넘었어요."}.get(code, f"인증키 오류(코드 {code})예요. 키를 다시 확인하세요."))
        why = f"응답 코드 {code or '없음'}"
    raise Stop(f"{month} 자료를 받지 못했어요({why}).")


def fetch(key, month):
    page, items = 1, []
    while True:
        root = call(key, month, page)
        got = root.findall(".//item")
        items += got
        if not got or len(items) >= int(root.findtext(".//totalCount") or 0):
            return items
        page += 1


def main():
    key = os.environ.get("MOLIT_KEY", "").strip()
    if not key:
        raise Stop("MOLIT_KEY가 비어 있어요. 저장소 Settings > Secrets and variables > Actions에 등록하세요.")
    if "%" in key:  # Encoding 키를 넣어도 동작하게
        key = urllib.parse.unquote(key)
    old = json.load(open(OUT, encoding="utf-8")) if os.path.exists(OUT) else {}
    seen = {tuple(d[:6]): d[7] for d in old.get("deals", [])} if old.get("source") == "molit" else None
    y, m, deals, names = TODAY.year, TODAY.month, [], {}
    for _ in range(MONTHS):
        for it in fetch(key, f"{y}{m:02d}"):
            g = lambda k: (it.findtext(k) or "").strip()
            if g("umdNm") != DONG or g("cdealType"):  # 다른 동, 해제된 거래 제외
                continue
            j = g("jibun")
            names[j] = [g("aptNm"), int(g("buildYear") or 0)]
            d = [j, f"{y % 100:02d}{m:02d}", int(g("dealDay")), int(g("dealAmount").replace(",", "")),
                 round(float(g("excluUseAr")), 2), int(g("floor") or 0), int(g("dealingGbn") == "직거래")]
            deals.append(d)
        y, m = (y - 1, 12) if m == 1 else (y, m - 1)
    if len(deals) < 100:
        raise Stop(f"거래가 {len(deals)}건뿐이라 이상해요. 기존 자료를 그대로 둡니다.")
    deals.sort(key=lambda d: (d[1], d[2], d[3]), reverse=True)
    for d in deals:  # d[7]: 처음 발견한 날(첫 수집분은 빈 값)
        d.append("" if seen is None else seen.get(tuple(d[:6]), TODAY.isoformat()))
    rows = ",\n".join(json.dumps(d, ensure_ascii=False, separators=(",", ":")) for d in deals)
    head = json.dumps({"source": "molit", "updated": TODAY.isoformat(), "names": names}, ensure_ascii=False)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(head[:-1] + ',\n"deals":[\n' + rows + "\n]}\n")
    print(f"성복동 {len(names)}개 단지, {len(deals)}건 저장. 새 거래 {sum(d[7] == TODAY.isoformat() for d in deals)}건")


if __name__ == "__main__":
    try:
        main()
    except Stop as e:
        sys.exit(f"::error::{e}")
