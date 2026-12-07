import re, sys, json
from lib import emit, S, SRC
from sutra_companion.phonetics import chant_reading, is_cjk

w = (SRC / 'web' / 'zhws_lengyan_shenzhou.wiki').read_text(encoding='utf-8')
w = re.sub(r'\{\{\*\|.*?\}\}\n', '\n', w, flags=re.S)
w = w[w.find('===第一會==='):w.find('[[category')]
parts = re.split(r'===(第[一二三四五]會)===', w)[1:]
ASM = {"第一會": ("毗盧真法會", "Vairocana's True Dharma Assembly"),
       "第二會": ("釋尊應化會", "Śākyamuni's Responsive Manifestation Assembly"),
       "第三會": ("觀音合同會", "Avalokiteśvara's Uniting Assembly"),
       "第四會": ("剛藏折攝會", "Vajragarbha's Subduing and Gathering Assembly"),
       "第五會": ("文殊弘傳會", "Mañjuśrī's Propagation Assembly")}
FIX = {"屍": "尸", "義": "乂", "嗔": "瞋", "歛": "斂"}   # Wikisource conversion artifacts / variants (see text_basis)

def cjk(s): return ''.join(c for c in s if is_cjk(c))
segs = []
assemblies = []
for k in range(0, len(parts), 2):
    name, body = parts[k], parts[k + 1]
    body = ''.join(FIX.get(c, c) for c in body).replace('喝囉剎婆。', '喝囉剎娑。')
    phrases = [p.strip() for p in re.split(r'[。\s]+', body) if cjk(p)]
    groups, cur = [], []
    for p in phrases:
        n = len(cjk(''.join(cur)))
        if cur and (n + len(cjk(p)) > 30 or (p.startswith('南無') and n >= 10) or p == '哆姪他'):
            groups.append(cur); cur = []
        cur.append(p)
    if cur: groups.append(cur)
    # merge a too-short tail into previous
    if len(groups) > 1 and len(cjk(''.join(groups[-1]))) < 8:
        tail = groups.pop(); groups[-1] = groups[-1] + tail
    assemblies.append((name, groups))

total_parts = {name: len(g) for name, g in assemblies}
for ai, (name, groups) in enumerate(assemblies, 1):
    zh_name, en_name = ASM[name]
    for gi, g in enumerate(groups, 1):
        zh = '．'.join(g) + ('。' if gi == len(groups) else '．')
        en = f"Śūraṅgama Mantra · Assembly {ai} of 5 ({en_name}) · part {gi}/{len(groups)} · chanted untranslated"
        note = None
        c = cjk(zh)
        if ai == 1 and gi == 1:
            note = f"Assembly {ai}: {name} {zh_name}. Opens with homage: namaḥ sattathāgatāya arhate samyaksaṃbuddhāya ('Homage to the Tathāgatas, the arhats, the perfectly awakened ones'), followed by homages to Buddhas, bodhisattvas, arhats, sages and devas."
        elif gi == 1:
            note = f"Assembly {ai}: {name} {zh_name}."
        if '悉怛多' in c and ('般怛囉' in c or '鉢怛囉' in c):
            note = (note + ' ' if note else '') + "悉怛多般怛囉 = Sitātapatrā, the 'White Parasol' (the deity and name of this dhāraṇī)."
        if '哆姪他唵阿那隸' in c:
            note = (note + ' ' if note else '') + "Heart mantra (心咒): tadyathā oṃ anale viśade vīra vajradhare bandha bandhani vajrapāṇi phaṭ hūṃ trūṃ phaṭ svāhā. Interpretive: 'Thus: Oṃ, O fiery one, O pure one, hero, vajra-holder, bind, bind! Vajra-hand, phaṭ! Hūṃ trūṃ phaṭ svāhā!'"
        segs.append(S(zh, en, note))

txt = ''.join(cjk(s['zh']) for s in segs)
print('segments', len(segs), 'chars', len(txt), {n: len(g) for n, g in assemblies})

READ = {"闍": "she", "那": "na", "般": "bo", "都": "du", "他": "tuo", "𤙖": "hong", "鞞": "pi", "麼": "mo", "什": "shi",
        "剎": "cha", "薄": "bo", "莎": "suo", "姥": "mu", "𠼐": "li", "㘕": "lan", "祗": "qi"}
emit("shurangama_mantra", {"zh": "楞嚴咒", "en": "Śūraṅgama Mantra (Sitātapatrā Dhāraṇī)"},
     ["楞嚴咒", "大佛頂首楞嚴神咒", "大白傘蓋陀羅尼", "Shurangama Mantra"], "mantra",
     {"canon": "T0945 (卷7), Ming-edition (明本) wording as used in the liturgy", "translator_zh": "般剌蜜帝 (attrib.)",
      "text_basis": "Modern liturgical text (禪門日誦 / 佛門必備課誦本 tradition, five assemblies 五會, about 2620 characters), taken from zh.wikisource 楞嚴經/楞嚴神咒 (liturgical transcription; 2622 CJK chars). Corrections to the Wikisource text: 屍→尸 and 義→乂 (simplified/traditional conversion artifacts; T0945 has 尸, 乂), 喝囉剎婆→喝囉剎娑 (T0945 and X0285), 歛→斂 and 嗔→瞋 (variant normalisation; the same text elsewhere uses 瞋). Cross-checked against the Ming-edition text in CBETA X13n0285 (蕅益智旭 楞嚴經文句). That copy has many gaiji gaps (跋, 鞞, 𤙖, 赧 are unrecoverable in the extraction); otherwise the differences are glyph variants (耽/躭, 蜜/密, 劍/劒, 喃/南, 嗔/瞋, 隸/隷) plus a few syllable variants (e.g. 毗陀夜闍 vs 毗陀耶闍, 伐/佛 in 什伐囉). Those are not adjudicated against a printed 課誦本. Readings: 若闍 is left as ruo she (some temples chant re she); 𠼐 = li, 㘕 = lan, 𤙖 = hong. NOT yet checked against the 427-line numbered 課誦本: segments are groups of the ．-separated phrases (about 26 syllables each), not numbered lines. The preceding verse and preface are in shurangama_invocation.json."},
     {"en": {"translator": "none: structural captions only (assembly / part), plus a few glosses and the heart-mantra restoration in note.en (AI draft, Claude)",
             "source": "sutra-companion; this dhāraṇī is chanted untranslated, and a reliable line-by-line Sanskrit restoration was not attempted",
             "license": "draft", "status": "draft"}},
     segs, readings=READ)
