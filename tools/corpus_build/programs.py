import json
from lib import CORPUS as C
(C / 'programs').mkdir(parents=True, exist_ok=True)
have = {p.stem for p in C.glob('*.json')}

def prog(pid, title, seq, notes, variants=None):
    """seq: list of (id, zh) in liturgical order; ids not in corpus go to todo with their position."""
    texts, todo = [], []
    for i, (tid, zh) in enumerate(seq):
        if tid in have:
            texts.append(tid)
        else:
            todo.append({"id": tid, "zh": zh, "position": i, "after": texts[-1] if texts else None})
    d = {"id": pid, "title": title, "texts": texts, "todo": todo, "notes": notes}
    if variants:
        d["variants"] = {tid: v for tid, v in variants.items() if tid in texts}
    (C / 'programs' / f'{pid}.json').write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding='utf-8')
    print(pid, len(texts), "texts;", "todo:", [t["id"] for t in todo])

prog("morning_service", {"zh": "早課", "en": "Morning Service"}, [
  ("shurangama_invocation", "南無楞嚴會上佛菩薩（三稱）＋ 楞嚴經偈「妙湛總持不動尊…」"),
  ("shurangama_mantra", "楞嚴咒"),
  ("great_compassion_mantra", "大悲咒"),
  ("ten_small_mantras", "十小咒（如意寶輪王陀羅尼…善天女咒）"),
  ("heart_sutra", "般若波羅蜜多心經"),
  ("praise_amitabha", "讚佛偈"),
  ("nianfo", "念佛、菩薩聖號"),
  ("pure_land_vow", "發願文（如：大慈菩薩發願偈 / 淨土文）"),
  ("three_refuges", "三皈依"),
  ("weituo_praise", "韋馱讚"),
  ("dedication_verse", "迴向偈"),
 ], "Common Chinese Mahayana morning service (朝時課誦), following the 禪門日誦 / 佛門必備課誦本 order. Practice varies between temples: some insert 爐香讚 at the start, chant 大悲咒 three times, or omit the 楞嚴咒 on short services. The operator should be able to skip texts or jump ahead. 'todo' lists texts in this order that are not yet in the corpus; 'position' is their index in the full liturgical order.")

prog("evening_service", {"zh": "晚課", "en": "Evening Service"}, [
  ("lotus_pool_invocation", "南無蓮池海會佛菩薩（三稱）"),
  ("amitabha_sutra", "佛說阿彌陀經"),
  ("rebirth_mantra", "往生咒（第一遍）"),
  ("rebirth_mantra", "往生咒（第二遍）"),
  ("rebirth_mantra", "往生咒（第三遍）"),
  ("great_repentance", "禮佛大懺悔文（八十八佛洪名寶懺）"),
  ("mengshan_food_offering", "蒙山施食儀"),
  ("praise_amitabha", "讚佛偈"),
  ("nianfo", "念佛、菩薩聖號"),
  ("pure_land_vow", "發願文（如：大慈菩薩發願偈 / 淨土文）"),
  ("three_refuges", "三皈依"),
  ("qielan_praise", "伽藍讚"),
  ("dedication_verse", "迴向偈"),
  ("samantabhadra_admonition", "普賢警眾偈"),
 ], "Common Chinese Mahayana evening service (暮時課誦). The 往生咒 is listed three times because it is normally chanted three times. On alternate days 禮佛大懺悔文 may be replaced, and some temples substitute the 八十八佛 or omit the 蒙山施食. Placement of 普賢警眾偈 varies: here it closes the service as in the Ming 諸經日誦集要; some books place it earlier. 'todo' lists texts in this order that are not yet in the corpus.")

prog("great_compassion_repentance_service", {"zh": "千手千眼大悲懺", "en": "Great Compassion Repentance"}, [
  ("great_compassion_invocation", "稱念聖號：南無大悲觀世音菩薩"),
  ("willow_water_praise", "楊枝淨水讚"),
  ("great_compassion_repentance_1", "大悲懺：供養、請聖、讚歎、作禮、發願 … 陀羅尼曰"),
  *[("great_compassion_mantra", f"大悲咒（第{n}遍）") for n in "一二三四五六七"],
  ("great_compassion_repentance_2", "觀世音菩薩說此咒已 … 懺悔、發願 … 皈命禮三寶"),
  *[("great_compassion_repentance_3", f"南無十方佛 … 南無總持王菩薩（第{n}遍）") for n in "一二三"],
  ("great_compassion_repentance_4", "南無大乘常住三寶 · 宣讀文疏 · 南無莊嚴無上佛菩提"),
  ("three_refuges", "三皈依"),
  ("avalokitesvara_praise", "聖觀自在讚"),
 ], "千手千眼大悲懺儀軌 as chanted at Fo Guang Shan (Hsi Lai Temple liturgy, 2021), compiled by 知禮 (CBETA "
    "T1950). The 大悲咒 is listed seven times and the 南無十方佛 block three times. The leader sets the real "
    "count, and the tracker accepts fewer or more: consecutive copies of a text may be left after any copy or "
    "extended after the last one. Spoken parts that are not in the corpus: 宣讀文疏 (the dedication, read "
    "between the two homages of part 4) and 主法開示 (the officiant's talk at the end, after 禮佛三拜). Three "
    "Refuges: FGS ends without 和南聖眾. The two praises (讚) are sung slowly, which the tracker does not yet "
    "follow well.")


def spellings(tid, changes):
    """Store just the affected passages, preserving IDs, punctuation and translation alignment."""
    if tid not in have:
        return {}
    segments = json.loads((C / f"{tid}.json").read_text(encoding="utf-8"))["segments"]
    out = {}
    for seg in segments:
        zh = seg["zh"]
        for old, new in changes.items():
            zh = zh.replace(old, new)
        if zh != seg["zh"]:
            out[seg["id"]] = zh
    return out


# The page numbers and the ten numbered sections are from IMG_6126.HEIC.
refuges = {"omit": ["three_refuges.004"]}  # both settings end with 一切無礙
amitabha = {"阿彌陀": "o mi tuo"}
nianfo_order = [
  ("incense_praise", "一、爐香讚"),
  ("lotus_pool_invocation", "南無蓮池海會佛菩薩（三稱）"),
  ("amitabha_sutra", "二、佛說阿彌陀經"),
  ("rebirth_preface", "經末結題、拔一切業障根本得生淨土陀羅尼"),
  *[("rebirth_mantra", f"三、往生咒（第{n}遍）") for n in "一二三"],
  ("praise_amitabha", "四、讚佛偈"),
  ("amitabha_recitation", "五、稱誦彌陀聖號"),
  ("bowing_vows", "六、拜願"),
  ("pure_land_prayer", "七、淨土文"),
  ("ten_directions_homage", "十方三世一切佛"),
  ("pure_land_vow", "八、大慈菩薩發願偈"),
  ("vow_completion", "情與無情，同圓種智"),
  ("ten_directions_homage", "十方三世一切佛"),
  ("three_refuges", "九、三皈依文"),
  ("pure_land_dedication", "十、回向偈"),
]
book_variants = {
    "amitabha_sutra": {
        "zh": spellings("amitabha_sutra", {"并諸": "並諸", "天雨曼": "雨天曼", "衣裓": "衣祴",
                                          "恆河": "恒河", "焰肩": "燄肩"}),
        "readings": {**amitabha, "阿": "o", "弗": "fo", "劫賓那": "jie bin nuo", "衣祴": "yi ge",
                     "盛眾妙華": "sheng zhong miao hua", "阿鞞跋致": "o bi ba zhi", "阿閦鞞佛": "o chu bi fo"},
    },
    "rebirth_mantra": {
        "zh": spellings("rebirth_mantra", {"彌利": "彌唎", "迦利": "迦隸"}),
        "readings": {"阿": "o", "阿彌唎都婆毗": "o mi li dou po pi"},
    },
    "praise_amitabha": {"readings": amitabha},
    "pure_land_vow": {
        "zh": spellings("pure_land_vow", {"大皈依": "大歸依", "用迴向": "用回向"}),
        "readings": amitabha,
    },
    "three_refuges": refuges,
}
prog("nianfo_service", {"zh": "念佛課誦程序", "en": "Amitābha Recitation Service"}, nianfo_order,
    "Photographed chant book, pp. 1–27 (data/corpus_src/test1219). The two titles on p. 18 may be skipped. "
    "Repeat the mantra three times. On p. 20 the leader sets the count for each form of the name. "
    "The paired columns on pp. 21–22 are the east and west sides of the assembly.",
    variants=book_variants)

refuges_order = [
  ("three_refuges", "七、三皈依文"),
  ("compassion_dedication", "八、回向偈（慈悲喜捨遍法界）"),
]
prog("refuges_dedication", {"zh": "三皈依文、回向偈", "en": "Three Refuges and Dedication"}, refuges_order,
    "Photographed chant book, pp. 60–61 (data/corpus_src/test1219). Only sections seven and eight are shown.",
    variants={"three_refuges": refuges})

offering_order = [
  ("offering_invocation", "南無靈山會上佛菩薩（三稱）"),
  ("offering_homages", "二、上供文"),
  ("food_transformation_mantra", "三、變食真言"),
  ("food_offering_verse", "此食色香味、唵誐誐曩"),
  ("heavenly_offering_praise", "四、天廚妙供讚"),
]
prog("food_offering", {"zh": "上供文、變食真言、天廚妙供讚", "en": "Food Offering"}, offering_order,
    "Photographed chant book, pp. 90–96 (data/corpus_src/test1219), sections two through four. "
    "The homages use three repetitions per name for 再回念各三遍. The operator can return to the "
    "first homage after a preliminary single pass. Each mantra on p. 94 is repeated independently. "
    "The p. 95 verse is recited once and the closing mantra three times.")

# Field test in page order. The printed 念佛課誦程序 itself ends on p. 27.
prog("test1219", {"zh": "課誦本試讀（念佛、三皈依、上供）", "en": "Chant Book Rehearsal"},
    nianfo_order + refuges_order + offering_order,
    "All photographed sections in page order (1–27, 60–61, 90–96). "
    "This is a rehearsal sequence. Use the individual programs for separate services.",
    variants=book_variants)
