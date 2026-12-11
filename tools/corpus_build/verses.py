from lib import emit, S, DRAFT_EN
from readings import derive

LIT = "Modern Chinese liturgy (佛門必備課誦本 / 禪門日誦 tradition, as printed in common 早晚課誦本), cross-checked against CBETA J19nB044 諸經日誦集要 (Ming liturgy)"

def V(tid, zh_title, en_title, aliases, segs, basis, category="verse", pairs=(), canon=None, tr=None, first=1):
    readings = derive(list(pairs)) if pairs else None
    src = {"text_basis": basis}
    if canon: src.update(canon)
    emit(tid, {"zh": zh_title, "en": en_title}, aliases, category, src,
         {"en": dict(tr or DRAFT_EN)}, segs, readings=readings, first=first)

V("incense_praise", "爐香讚", "Incense Praise", ["香讚", "爐香乍爇"], [
  S("爐香乍爇，法界蒙熏，諸佛海會悉遙聞，",
    "The incense in the censer is now lit; its fragrance pervades the Dharma realm, and the ocean-wide assemblies of all Buddhas perceive it from afar."),
  S("隨處結祥雲，誠意方殷，諸佛現全身。",
    "Everywhere it gathers into auspicious clouds; as our sincerity is earnest, the Buddhas appear in their full forms."),
  S("南無香雲蓋菩薩摩訶薩。",
    "Homage to the Bodhisattva Mahāsattva Canopy of Incense Clouds.", "Chanted three times (三稱).", repeat=3),
 ], LIT + ". Ming text has 誠意方慇; modern books print 方殷 (same reading).",
 pairs=[("爐香乍爇", "lu xiang zha ruo")])

V("sutra_opening_verse", "開經偈", "Verse for Opening a Sutra", ["開經偈", "無上甚深微妙法"], [
  S("無上甚深微妙法，百千萬劫難遭遇，",
    "The unsurpassed, profound, subtle and wondrous Dharma is hard to encounter in hundreds of thousands of millions of kalpas."),
  S("我今見聞得受持，願解如來真實義。",
    "Now that I can see, hear, receive and uphold it, may I understand the true meaning of the Tathāgata's teaching."),
 ], LIT + "; identical in both. Attributed to Empress Wu Zetian.")

V("three_refuges", "三皈依", "The Threefold Refuge", ["三皈依", "三歸依", "自皈依佛"], [
  S("自皈依佛，當願眾生，體解大道，發無上心。",
    "I take refuge in the Buddha, wishing that all beings understand the great Way and bring forth the unsurpassed mind of awakening."),
  S("自皈依法，當願眾生，深入經藏，智慧如海。",
    "I take refuge in the Dharma, wishing that all beings deeply enter the treasury of the sutras, with wisdom as vast as the sea."),
  S("自皈依僧，當願眾生，統理大眾，一切無礙。",
    "I take refuge in the Sangha, wishing that all beings guide the great assembly in harmony, wholly without obstruction."),
  dict(S("和南聖眾。",
    "With palms joined, I bow to the noble assembly.", "和南 transliterates Sanskrit vandana, a respectful bow."),
       optional=True),   # not chanted everywhere (e.g. Fo Guang Shan): program mode may skip it
 ], LIT + ". Wording from the Avataṃsaka Sūtra (T0279 淨行品), with 自皈依 in place of 自歸於. Some temples end without 和南聖眾.",
 canon={"canon": "T0279 (淨行品)", "translator_zh": "實叉難陀"},
 pairs=[("和南聖眾", "he nan sheng zhong"), ("深入經藏", "shen ru jing zang")])

V("dedication_verse", "迴向偈", "Dedication of Merit (Pure Land)", ["迴向偈", "回向偈", "願以此功德莊嚴佛淨土"], [
  S("願以此功德，莊嚴佛淨土，上報四重恩，下濟三途苦。",
    "May the merit of this practice adorn the Buddha's Pure Land, repaying the four great kindnesses above and relieving the suffering of the three lower realms below."),
  S("若有見聞者，悉發菩提心，盡此一報身，同生極樂國。",
    "May all who see or hear of it bring forth the bodhi mind, and when this life is over, be born together in the Land of Ultimate Bliss."),
 ], LIT + ". Ming text writes 三塗; modern books print 三途 (same reading).")

V("universal_dedication", "普回向", "Universal Dedication of Merit", ["回向偈", "願以此功德普及於一切"], [
  S("願以此功德，普及於一切，我等與眾生，皆共成佛道。",
    "May the merit of this practice extend to all, so that we and all living beings together attain the Buddha Way."),
 ], LIT + "; identical in both. From the Lotus Sūtra, ch. 7 (T0262).",
 canon={"canon": "T0262 (化城喻品)", "translator_zh": "鳩摩羅什"})

V("praise_amitabha", "讚佛偈", "Praise of Amitābha Buddha", ["讚佛偈", "阿彌陀佛身金色", "彌陀讚"], [
  S("阿彌陀佛身金色，相好光明無等倫。",
    "Amitābha Buddha's body is golden; the radiance of the Buddha's excellent marks is beyond compare."),
  S("白毫宛轉五須彌，紺目澄清四大海。",
    "The white curl between the brows winds round five Mount Sumerus; the deep-blue eyes are clear as the four great oceans."),
  S("光中化佛無數億，化菩薩眾亦無邊。",
    "Within that light are countless millions of manifested Buddhas, and hosts of manifested bodhisattvas without limit."),
  S("四十八願度眾生，九品咸令登彼岸。",
    "With forty-eight vows the Buddha delivers living beings, bringing all, in the nine grades of birth, to the other shore."),
 ], LIT + "; identical in both. The 南無西方極樂世界… invocation that follows is in nianfo.json.",
 pairs=[("紺目澄清", "gan mu cheng qing")])

V("nianfo", "念佛", "Recitation of Amitābha Buddha's Name", ["念佛", "南無阿彌陀佛", "佛號"], [
  S("南無西方極樂世界，三十六萬億，一十一萬九千五百，同名同號，大慈大悲，阿彌陀佛。",
    "Homage to the greatly kind and compassionate Amitābha Buddha of the Western Land of Ultimate Bliss, one of thirty-six trillion, one hundred nineteen thousand, five hundred Buddhas of the same name.",
    "Chanted once, slowly, by the leader or the assembly. Some temples use the short form 南無西方極樂世界，大慈大悲阿彌陀佛."),
  S("南無阿彌陀佛", "Homage to Amitābha Buddha.",
    "Repeated many times, often while circumambulating (繞佛); the count varies.", repeat=10),
  S("阿彌陀佛", "Amitābha Buddha.",
    "Four-syllable form, repeated many times, often while seated; the count varies.", repeat=10),
  S("南無觀世音菩薩", "Homage to Avalokiteśvara (Guanyin) Bodhisattva.", "Chanted three times.", repeat=3),
  S("南無大勢至菩薩", "Homage to Mahāsthāmaprāpta Bodhisattva.", "Chanted three times.", repeat=3),
  S("南無清淨大海眾菩薩", "Homage to the bodhisattvas of the pure, ocean-wide assembly.", "Chanted three times.", repeat=3),
 ], LIT + ". Follows 讚佛偈 in the morning and evening services. Repeat counts are typical, not fixed: the operator or tracker should expect more or fewer.",
 category="liturgy",
 pairs=[("三十六萬億一十一萬九千五百", "san shi liu wan yi yi shi yi wan jiu qian wu bai"), ("大勢至", "da shi zhi")])

V("four_great_vows", "四弘誓願", "The Four Great Vows", ["四弘誓願", "眾生無邊誓願度"], [
  S("眾生無邊誓願度，", "Living beings are countless: I vow to liberate them all."),
  S("煩惱無盡誓願斷，", "Afflictions are endless: I vow to end them all."),
  S("法門無量誓願學，", "Dharma gates are measureless: I vow to learn them all."),
  S("佛道無上誓願成。", "The Buddha Way is unsurpassed: I vow to attain it."),
 ], LIT + "; identical in both. Often chanted three times as a whole. Some liturgies add a second stanza beginning 自性眾生誓願度.")

V("repentance_verse", "懺悔偈", "Verse of Repentance", ["懺悔偈", "懺悔文", "往昔所造諸惡業"], [
  S("往昔所造諸惡業，皆由無始貪瞋癡，",
    "All the harmful karma I have created in the past arises from beginningless greed, anger, and delusion."),
  S("從身語意之所生，一切我今皆懺悔。",
    "Born of my body, speech, and mind, all of it I now repent."),
 ], LIT + "; identical to the Ming text. From the Avataṃsaka Sūtra, Samantabhadra's vows (T0293, 般若 tr.), which has 一切我今皆懺悔. Often chanted three times.",
 canon={"canon": "T0293", "translator_zh": "般若"})

V("samantabhadra_admonition", "普賢警眾偈", "Samantabhadra's Verse of Admonition", ["普賢警眾偈", "警眾偈", "是日已過"], [
  S("是日已過，命亦隨減，如少水魚，斯有何樂？",
    "This day has passed, and our life is shorter by as much; like fish in a shrinking pool, what joy is there in this?"),
  S("大眾！當勤精進，如救頭燃，但念無常，慎勿放逸。",
    "Great assembly! Strive diligently, as if putting out a fire on your own head. Be mindful only of impermanence, and take care not to be lax."),
 ], LIT + ". The Ming text has 如救頭然 and 甚勿放逸; modern books print 如救頭燃 and 慎勿放逸 (頭然/頭燃 are read the same way; 甚/慎 are both shen).")
