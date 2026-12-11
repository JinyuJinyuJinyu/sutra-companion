import json
from lib import CORPUS as C
(C / 'programs').mkdir(parents=True, exist_ok=True)
have = {p.stem for p in C.glob('*.json')}

def prog(pid, title, seq, notes):
    """seq: list of (id, zh) in liturgical order; ids not in corpus go to todo with their position."""
    texts, todo = [], []
    for i, (tid, zh) in enumerate(seq):
        if tid in have:
            texts.append(tid)
        else:
            todo.append({"id": tid, "zh": zh, "position": i, "after": texts[-1] if texts else None})
    d = {"id": pid, "title": title, "texts": texts, "todo": todo, "notes": notes}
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
