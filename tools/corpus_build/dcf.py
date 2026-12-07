import sys
from lib import emit, S, DRAFT_EN
from readings import derive
from sutra_companion.phonetics import is_cjk

B53 = [("普光", "Universal Light"), ("普明", "Universal Brightness"), ("普淨", "Universal Purity"),
 ("多摩羅跋栴檀香", "Tamāla-Leaf Sandalwood Fragrance"), ("栴檀光", "Sandalwood Light"), ("摩尼幢", "Maṇi-Jewel Banner"),
 ("歡喜藏摩尼寶積", "Treasury of Joy, Heap of Maṇi Jewels"), ("一切世間樂見上大精進", "Supreme Great Vigor, Whom All the World Delights to See"),
 ("摩尼幢燈光", "Maṇi-Banner Lamplight"), ("慧炬照", "Shining Torch of Wisdom"), ("海德光明", "Ocean of Virtue Radiance"),
 ("金剛牢強普散金光", "Vajra-Firm, Everywhere Scattering Golden Light"), ("大強精進勇猛", "Great Strength, Vigor and Valor"),
 ("大悲光", "Light of Great Compassion"), ("慈力王", "King of the Power of Kindness"), ("慈藏", "Treasury of Kindness"),
 ("栴檀窟莊嚴勝", "Sandalwood Grotto, Adorned and Victorious"), ("賢善首", "Foremost in Worthiness and Goodness"), ("善意", "Good Intention"),
 ("廣莊嚴王", "King of Vast Adornment"), ("金華光", "Golden Flower Light"), ("寶蓋照空自在力王", "Jewel Canopy Illumining Space, King of Sovereign Power"),
 ("虛空寶華光", "Jewel-Flower Light of Space"), ("琉璃莊嚴王", "King Adorned with Lapis Lazuli"), ("普現色身光", "Light of the Universally Manifest Form Body"),
 ("不動智光", "Light of Unmoving Wisdom"), ("降伏眾魔王", "King Who Subdues All Māras"), ("才光明", "Radiance of Talent"),
 ("智慧勝", "Victorious Wisdom"), ("彌勒仙光", "Maitreya Sage Light"), ("善寂月音妙尊智王", "Wholesome Stillness, Moon Voice, Wondrous Venerable King of Wisdom"),
 ("世淨光", "Pure Light of the World"), ("龍種上尊王", "Supreme Venerable King of the Dragon Lineage"), ("日月光", "Sun and Moon Light"),
 ("日月珠光", "Sun and Moon Pearl Light"), ("慧幢勝王", "Victorious King of the Wisdom Banner"), ("師子吼自在力王", "Lion's Roar, King of Sovereign Power"),
 ("妙音勝", "Victorious Wondrous Sound"), ("常光幢", "Banner of Constant Light"), ("觀世燈", "Lamp Beholding the World"),
 ("慧威燈王", "King of the Lamp of Majestic Wisdom"), ("法勝王", "Victorious King of Dharma"), ("須彌光", "Sumeru Light"),
 ("須摩那華光", "Sumanā Flower Light"), ("優曇缽羅華殊勝王", "Supreme King of the Udumbara Flower"), ("大慧力王", "King of the Power of Great Wisdom"),
 ("阿閦毘歡喜光", "Akṣobhya, Joyful Light"), ("無量音聲王", "King of Measureless Sound"), ("才光", "Light of Talent"),
 ("金海光", "Golden Ocean Light"), ("山海慧自在通王", "Mountain-and-Sea Wisdom, King of Sovereign Penetration"), ("大通光", "Light of Great Penetration"),
 ("一切法常滿王", "King Ever Full of All Dharmas")]
B35 = [("釋迦牟尼", "Śākyamuni"), ("金剛不壞", "Indestructible Vajra"), ("寶光", "Jewel Light"), ("龍尊王", "Venerable King of Dragons"),
 ("精進軍", "Army of Vigor"), ("精進喜", "Joy of Vigor"), ("寶火", "Jewel Fire"), ("寶月光", "Jewel Moonlight"), ("現無愚", "Manifesting Freedom from Delusion"),
 ("寶月", "Jewel Moon"), ("無垢", "Stainless"), ("離垢", "Free of Stain"), ("勇施", "Courageous Giving"), ("清淨", "Purity"),
 ("清淨施", "Pure Giving"), ("娑留那", "Varuṇa"), ("水天", "Water Deva"), ("堅德", "Firm Virtue"), ("栴檀功德", "Sandalwood Merit"),
 ("無量掬光", "Measureless Handfuls of Light"), ("光德", "Virtue of Light"), ("無憂德", "Virtue Free of Sorrow"), ("那羅延", "Nārāyaṇa"),
 ("功德華", "Flower of Merit"), ("蓮華光遊戲神通", "Lotus Light, Playing in Spiritual Powers"), ("財功德", "Merit of Wealth"), ("德念", "Mindful of Virtue"),
 ("善名稱功德", "Merit of Good Renown"), ("紅燄帝幢王", "King of the Red-Flame Imperial Banner"), ("善遊步功德", "Merit of Skilful Wandering"),
 ("鬥戰勝", "Victorious in Battle"), ("善遊步", "Skilful Wandering"), ("周匝莊嚴功德", "Merit Adorned All Around"), ("寶華遊步", "Wandering among Jewel Flowers"),
 ("寶蓮華善住娑羅樹王", "Jewel Lotus Well Abiding, King of Sāla Trees")]

def cjk(s): return ''.join(c for c in s if is_cjk(c))
def names(lst, first_note):
    out, cur = [], []
    for zh, en in lst:
        cur.append((zh, en))
        if len(cjk(''.join('南無' + z + '佛' for z, _ in cur))) >= 10:
            out.append(cur); cur = []
    if cur:
        if len(cjk(''.join('南無' + z + '佛' for z, _ in cur))) < 8 and out: out[-1] += cur
        else: out.append(cur)
    segs = []
    for i, g in enumerate(out):
        zh = '．'.join(f"南無{z}佛" for z, _ in g) + '。'
        en = ' '.join(f"Homage to {e} Buddha." for _, e in g)
        segs.append(S(zh, en, first_note if i == 0 else None))
    return segs

SEG = [
 S("大慈大悲愍眾生，大喜大捨濟含識，", "Great in kindness and compassion, you pity living beings; great in joy and equanimity, you rescue all sentient beings;"),
 S("相好光明以自嚴，眾等至心皈命禮。", "adorned with the radiance of your marks and signs: we all, with utmost sincerity, take refuge and bow to you."),
 S("南無皈依金剛上師。皈依佛．皈依法．皈依僧。", "Homage and refuge to the Vajra Master. I take refuge in the Buddha, I take refuge in the Dharma, I take refuge in the Sangha.",
   "Some modern books omit 南無皈依金剛上師; 書玉's 1709 commentary (J30nB260) and the Ming liturgy include it."),
 S("我今發心，不為自求人天福報，聲聞緣覺，乃至權乘諸位菩薩；", "I now resolve: not seeking for myself the blessings of humans and devas, nor the attainments of śrāvakas and pratyekabuddhas, nor even of bodhisattvas of the provisional vehicles,"),
 S("唯依最上乘，發菩提心，願與法界眾生，一時同得阿耨多羅三藐三菩提。", "but relying only on the supreme vehicle, I bring forth the bodhi mind, vowing that together with all beings of the Dharma Realm I may at once attain anuttarā samyaksaṃbodhi."),
 S("南無皈依十方盡虛空界一切諸佛。", "Homage and refuge to all the Buddhas throughout the ten directions, to the ends of space."),
 S("南無皈依十方盡虛空界一切尊法。", "Homage and refuge to all the venerable Dharma throughout the ten directions, to the ends of space."),
 S("南無皈依十方盡虛空界一切賢聖僧。", "Homage and refuge to all the worthy and holy Sangha throughout the ten directions, to the ends of space."),
 S("南無如來．應供．正遍知．明行足．善逝．世間解．", "Homage to the Tathāgata, Worthy of Offerings, Truly and Universally Awakened, Perfect in Knowledge and Conduct, Well-Gone, Knower of the World,",
   "The ten epithets of a Buddha. 書玉 notes that 善逝 and 世間解 are two epithets and should not be run together."),
 S("無上士．調御丈夫．天人師．佛．世尊。", "Unsurpassed One, Tamer of Those to Be Tamed, Teacher of Devas and Humans, Buddha, World-Honored One."),
]
SEG += names(B53, "The 53 Buddhas (五十三佛), added before the 35 Buddhas by 不動 in the Song (書玉, J30nB260). Each name is one prostration; 書玉 instructs taking a breath after each name and not running 南無 into the previous name.")
SEG += names(B35, "The 35 Buddhas of confession (三十五佛), from the 三十五佛名禮懺文 tradition.")
SEG += [
 S("南無法界藏身阿彌陀佛。", "Homage to Amitābha Buddha, whose body is the treasury of the Dharma Realm."),
 S("如是等一切世界諸佛世尊，常住在世，是諸世尊，當慈念我。", "All such Buddhas, World-Honored Ones, of every world, who abide forever in the world: may these World-Honored Ones be kindly mindful of me."),
 S("若我此生，若我前生，從無始生死以來所作眾罪，", "Whatever offenses I have committed, in this life or in former lives, throughout beginningless birth and death,"),
 S("若自作，若教他作，見作隨喜；", "whether I did them myself, urged others to do them, or rejoiced on seeing them done;"),
 S("若塔若僧，若四方僧物，若自取，若教他取，見取隨喜；", "whether taking what belongs to stūpas or to the Sangha, or the property of the Sangha of the four directions, whether I took it myself, urged others to take it, or rejoiced on seeing it taken;"),
 S("五無間罪，若自作，若教他作，見作隨喜；", "the five offenses leading to the uninterrupted hell, whether I did them myself, urged others to do them, or rejoiced on seeing them done;"),
 S("十不善道，若自作，若教他作，見作隨喜。", "the ten unwholesome paths of action, whether I did them myself, urged others to do them, or rejoiced on seeing them done."),
 S("所作罪障，或有覆藏，或不覆藏，", "The offenses and obstructions I have created, whether concealed or not concealed,"),
 S("應墮地獄、餓鬼、畜生、諸餘惡趣、邊地下賤及蔑戾車，", "for which I should fall into the hells, among hungry ghosts or animals, into the other evil destinies, into border lands, low birth, or among the mlecchas,"),
 S("如是等處，所作罪障，今皆懺悔。", "into such places as these: all these offenses and obstructions I have created, I now repent of them all."),
 S("今諸佛世尊，當證知我，當憶念我。", "Now may the Buddhas, World-Honored Ones, bear witness to me and keep me in mind."),
 S("我復於諸佛世尊前，作如是言：", "And before the Buddhas, World-Honored Ones, I further say these words:"),
 S("若我此生，若我餘生，曾行布施，或守淨戒，乃至施與畜生一摶之食；", "Whatever I have done in this life or in other lives: practising giving, or keeping the pure precepts, even giving a single morsel of food to an animal;"),
 S("或修淨行所有善根，成就眾生所有善根，", "all the good roots of cultivating pure conduct, all the good roots of bringing beings to maturity,"),
 S("修行菩提所有善根，及無上智所有善根。", "all the good roots of practising for bodhi, and all the good roots of the unsurpassed wisdom:"),
 S("一切合集，校計籌量，皆悉迴向阿耨多羅三藐三菩提。", "all of these, gathered together, reckoned and weighed, I dedicate entirely to anuttarā samyaksaṃbodhi."),
 S("如過去未來現在諸佛所作迴向，我亦如是迴向。", "Just as the Buddhas of the past, future and present have dedicated their merit, so too do I dedicate mine."),
 S("眾罪皆懺悔，諸福盡隨喜，及請佛功德，願成無上智。", "I repent of all offenses; I rejoice in all blessings, and in the merit of requesting the Buddhas to teach. May I attain the unsurpassed wisdom."),
 S("去來現在佛，於眾生最勝，無量功德海，我今皈命禮。", "Buddhas of the past, future and present, most excellent among beings, oceans of measureless merit: I now take refuge and bow to you."),
]
V = [
 ("所有十方世界中，三世一切人師子，我以清淨身語意，一切遍禮盡無餘。", "To all the lions among humans of the three times, in every world of the ten directions, I bow with pure body, speech and mind, to every one, leaving none out."),
 ("普賢行願威神力，普現一切如來前，一身復現剎塵身，一一遍禮剎塵佛。", "By the majestic power of Samantabhadra's practices and vows I appear before every Tathāgata; one body manifests bodies as many as the dust-motes of lands, each bowing to Buddhas as many as the dust-motes of lands."),
 ("於一塵中塵數佛，各處菩薩眾會中，無盡法界塵亦然，深信諸佛皆充滿。", "In a single dust-mote are Buddhas as many as dust-motes, each amid an assembly of bodhisattvas; so too in the endless dust-motes of the Dharma Realm. I deeply trust that Buddhas fill them all."),
 ("各以一切音聲海，普出無盡妙言辭，盡於未來一切劫，讚佛甚深功德海。", "With oceans of every kind of sound, sending forth endless wondrous words, through all the kalpas of the future I praise the Buddhas' profound ocean of merit."),
 ("以諸最勝妙華鬘，妓樂塗香及傘蓋，如是最勝莊嚴具，我以供養諸如來。", "With the finest garlands of wondrous flowers, music, scented ointments and parasols, with such supreme adornments I make offerings to all the Tathāgatas."),
 ("最勝衣服最勝香，末香燒香與燈燭，一一皆如妙高聚，我悉供養諸如來。", "The finest garments and the finest fragrances, powdered incense, burning incense, lamps and candles, each heaped as high as Mount Sumeru: all these I offer to the Tathāgatas."),
 ("我以廣大勝解心，深信一切三世佛，悉以普賢行願力，普遍供養諸如來。", "With a mind of vast and superior understanding, deeply trusting all the Buddhas of the three times, by the power of Samantabhadra's practices and vows I make offerings everywhere to all the Tathāgatas."),
 ("我昔所造諸惡業，皆由無始貪瞋癡，從身語意之所生，一切我今皆懺悔。", "All the harmful karma I have created in the past, arising from beginningless greed, anger and delusion, born of body, speech and mind: of all of it I now repent."),
 ("十方一切諸眾生，二乘有學及無學，一切如來與菩薩，所有功德皆隨喜。", "In all the merit of every being of the ten directions, of those of the two vehicles still training and beyond training, and of all Tathāgatas and bodhisattvas, I rejoice."),
 ("十方所有世間燈，最初成就菩提者，我今一切皆勸請，轉於無上妙法輪。", "The lamps of the world in the ten directions, who have just attained bodhi: I now request every one of them to turn the unsurpassed, wondrous Dharma wheel."),
 ("諸佛若欲示涅槃，我悉至誠而勸請，惟願久住剎塵劫，利樂一切諸眾生。", "If any Buddha wishes to show the entry into nirvāṇa, I sincerely request them to remain for kalpas as many as the dust-motes of lands, to benefit and gladden all beings."),
 ("所有禮讚供養福，請佛住世轉法輪，隨喜懺悔諸善根，迴向眾生及佛道。", "The blessings of bowing, praising and making offerings, of requesting the Buddhas to remain in the world and turn the Dharma wheel, and the good roots of rejoicing and repenting: I dedicate them to all beings and to the Buddha Way."),
 ("願將以此勝功德，迴向無上真法界，性相佛法及僧伽，二諦融通三昧印。", "May this supreme merit be dedicated to the unsurpassed true Dharma Realm: to nature and characteristics, to Buddha, Dharma and Sangha, and to the samādhi-seal in which the two truths interpenetrate."),
 ("如是無量功德海，我今皆悉盡迴向，所有眾生身口意，見惑彈謗我法等。", "Such an ocean of measureless merit I now dedicate in full. Whatever beings' karma of body, speech and mind, deluded views, slander, and clinging to self and dharmas,"),
 ("如是一切諸業障，悉皆消滅盡無餘，念念智周於法界，廣度眾生皆不退。", "may all such karmic obstructions be wholly extinguished, leaving nothing behind. May wisdom, thought after thought, pervade the Dharma Realm, widely liberating beings so that none turn back."),
 ("乃至虛空世界盡，眾生及業煩惱盡，如是四法廣無邊，願今迴向亦如是。", "Until space and the worlds come to an end, until beings, their karma and their afflictions come to an end: as these four are vast and boundless, so too is my present dedication."),
]
for k, (zh, en) in enumerate(V):
    SEG.append(S(zh, en, "Samantabhadra's vow verses (普賢行願品偈, T0293 卷40), stanzas as chanted in the 大懺悔." if k == 0 else
                 ("The last stanzas (願將以此勝功德 … 願今迴向亦如是) are a liturgical addition not found in T0293." if k == 12 else None)))
SEG.append(S("南無大行普賢菩薩。", "Homage to Samantabhadra Bodhisattva of Great Practice.", "Chanted three times.", repeat=3))

PAIRS = [("歡喜藏", "huan xi zang"), ("慈藏", "ci zang"), ("法界藏身", "fa jie zang shen"), ("覆藏", "fu cang"),
         ("剎塵", "cha chen"), ("權乘", "quan sheng"), ("最上乘", "zui shang sheng"), ("二乘", "er sheng"),
         ("大行", "da xing"), ("調御", "tiao yu"), ("應供", "ying gong"), ("妓樂", "ji yue"), ("彈謗", "tan bang"),
         ("一摶", "yi tuan"), ("校計", "jiao ji"), ("籌量", "chou liang"), ("降伏", "xiang fu"), ("龍種", "long zhong"),
         ("阿閦毘", "a chu pi"), ("三昧", "san mei"), ("塵數", "chen shu"), ("相好", "xiang hao"), ("性相", "xing xiang"),
         ("餘生", "yu sheng"), ("勝解", "sheng jie"), ("妙高聚", "miao gao ju"), ("蔑戾車", "mie li che"), ("周匝", "zhou za"),
         ("阿耨多羅三藐三菩提", "a nou duo luo san miao san pu ti"), ("須摩那", "xu mo nuo"), ("那羅延", "nuo luo yan"), ("娑留那", "suo liu nuo"),
         ("優曇缽羅", "you tan bo luo"), ("娑羅", "suo luo"), ("多摩羅跋栴檀", "duo mo luo ba zhan tan"), ("師子吼", "shi zi hou"),
         ("人師子", "ren shi zi"), ("轉於", "zhuan yu"), ("轉法輪", "zhuan fa lun"), ("所作", "suo zuo"), ("教他", "jiao ta"), ("彌勒", "mi le")]

emit("great_repentance", {"zh": "禮佛大懺悔文", "en": "The Great Repentance before the Eighty-Eight Buddhas"},
     ["大懺悔", "八十八佛大懺悔文", "禮佛大懺悔文", "88 Buddhas Repentance"], "liturgy",
     {"canon": "liturgical compilation: 35-Buddha confession (三十五佛名禮懺文, attrib. 不空) + 53 Buddhas (prefixed by 不動, Song) + 普賢行願品 verses (T0293 卷40)",
      "text_basis": "Modern 課誦本 wording. Verified character by character against CBETA J19nB044 諸經日誦集要 (Ming) and J30nB260 書玉《大懺悔文略解》(1709), and compared with the zh.wikisource transcription 八十八佛大懺悔文. Where J19 and 書玉 differ, 書玉 is followed: 至心皈命禮 (J19 志心歸命禮), 皈依 throughout (J19 歸依), 南無皈依十方… with 南無, 山海慧自在通王佛 (J19 山海會; T0262 and 書玉 慧), 妙言辭 (J19 言詞; T0293 and 書玉 辭). Kept with J19/書玉 against some modern printings: 南無皈依金剛上師 (some books omit it), 須摩那華光佛 (some 須曼那), 優曇缽羅 (some 優壇), 師子吼 (some 獅子吼), 妓樂 (some 伎樂), 所作眾罪 (some 所做), 布施 (some 佈施). Glyph normalisation: 迴向 (書玉 回向), 鬥戰勝, 紅燄, 貪瞋癡 (J19 嗔). Not included: the opening 南無本師釋迦牟尼佛 (three times) that some temples add. Each Buddha name is one prostration; names are grouped two or three per segment for display."},
     {"en": DRAFT_EN}, SEG, readings=derive(PAIRS))
