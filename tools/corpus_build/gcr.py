"""千手千眼大悲懺 (Great Compassion Repentance) and the praises around it, as chanted in the
Fo Guang Shan liturgy: invocation, 楊枝淨水讚, the repentance in four parts (the 大悲咒 between
parts 1 and 2 is great_compassion_mantra), and 聖觀自在讚. Programs: programs.py.

Chinese = the modern liturgical wording (知禮's 行法 as revised in later liturgy). Checked against
CBETA T46n1950 千手眼大悲心咒行法 (知禮), J19nB044 諸經日誦集要 and the FGS liturgy (2021). English =
our own unreviewed draft.
"""
from lib import emit, S, DRAFT_EN
from readings import derive

LIT = "Modern Chinese liturgy as chanted at Fo Guang Shan (佛光山), checked against the FGS 大悲懺 liturgy (2021)"
T1950 = "CBETA T46n1950 千手眼大悲心咒行法 (四明知禮)"


def V(tid, zh_title, en_title, aliases, segs, basis, category="liturgy", pairs=(), canon=None):
    src = {"text_basis": basis}
    if canon:
        src.update(canon)
    emit(tid, {"zh": zh_title, "en": en_title}, aliases, category, src, {"en": dict(DRAFT_EN)}, segs,
         readings=derive(list(pairs)) if pairs else None)


V("great_compassion_invocation", "稱念聖號", "Invocation of Great Compassion Avalokiteśvara",
  ["南無大悲觀世音菩薩", "稱念聖號"], [
  S("南無大悲觀世音菩薩", "Homage to Avalokiteśvara, the Bodhisattva of Great Compassion.",
    "Opens the Great Compassion Repentance. Usually chanted three times; the count varies.", repeat=3),
 ], LIT + ". The opening invocation of the service.")

V("willow_water_praise", "楊枝淨水讚", "Praise of the Pure Water on the Willow Branch",
  ["楊枝淨水讚", "楊枝淨水"], [
  S("楊枝淨水，徧灑三千，", "Pure water from the willow branch is sprinkled over the three-thousandfold world."),
  S("性空八德利人天，", "Empty in nature, with its eight virtues it benefits humans and devas,"),
  S("福壽廣增延，", "greatly increasing and prolonging good fortune and long life."),
  S("滅罪消愆，火燄化紅蓮。", "It wipes out wrongdoing and dissolves faults, and turns flames into red lotuses."),
  S("南無觀世音菩薩摩訶薩", "Homage to Avalokiteśvara Bodhisattva-Mahāsattva.",
    "Chanted three times. Many books close with 南無清涼地菩薩摩訶薩 instead.", repeat=3),
 ], LIT + ". A slow sung praise (讚). The Ming text in CBETA J19nB044 諸經日誦集要 (嚴淨儀) reads 楊枝淨水，"
    "遍灑三千，性空八德利人天，餓鬼免針咽，滅罪除愆，火燄化紅蓮. Modern books have 福壽廣增延 for 餓鬼免針咽 and "
    "消愆 for 除愆. FGS writes 徧 and chants it pian.",
  category="verse", pairs=[("徧", "pian")])

# ---- the repentance (知禮's 千手眼大悲心咒行法, in its modern liturgical form) ----------------------
P1 = [
  S("一切恭敬", "Let all be reverent.", "Called by the leader of the chanting."),
  S("一心頂禮，十方常住三寶。", "With one mind we bow to the ever-abiding Three Jewels of the ten directions."),
  S("是諸眾等，各各胡跪，嚴持香華，如法供養。",
    "All of this assembly kneel, solemnly holding incense and flowers, and make offerings according to the Dharma."),
  S("願此香花雲，徧滿十方界，", "May these clouds of incense and flowers spread through every realm in all directions,"),
  S("一一諸佛土，無量香莊嚴，", "adorning every buddha land with boundless fragrance,"),
  S("具足菩薩道，成就如來香。", "fulfilling the bodhisattva path and perfecting the fragrance of the Tathāgata."),
  S("我此香華徧十方，", "May this incense and these flowers reach everywhere, in every direction,"),
  S("以為微妙光明臺，諸天音樂天寶香，諸天餚饍天寶衣，",
    "and become a subtle and wondrous tower of light, with heavenly music and precious heavenly incense, "
    "heavenly food and precious heavenly robes,"),
  S("不可思議妙法塵，一一塵出一切塵，一一塵出一切法，",
    "inconceivable and wondrous objects of the Dharma: each mote brings forth all motes, each mote brings forth all dharmas,"),
  S("旋轉無礙互莊嚴，徧至十方三寶前，",
    "turning freely and adorning one another, reaching the Three Jewels in all ten directions."),
  S("十方法界三寶前，悉有我身修供養，",
    "Wherever the Three Jewels are, throughout the Dharma realm, I am there in person, making offerings;"),
  S("一一皆悉徧法界，彼彼無雜無障礙，",
    "each offering pervades the whole Dharma realm, none mixing with or hindering another."),
  S("盡未來際作佛事，普熏法界諸眾生，蒙熏皆發菩提心，",
    "To the end of time they do the Buddha's work, perfuming all beings of the Dharma realm, "
    "and all who are perfumed arouse the bodhi mind,"),
  S("同入無生證佛智。", "together entering the unborn and realizing the Buddha's wisdom."),
  S("供養已，一切恭敬。", "The offering is complete. Let all be reverent."),
  S("南無過去正法明如來，現前觀世音菩薩，",
    "Homage to the Tathāgata Bright True Dharma of the past, now present as Avalokiteśvara Bodhisattva!"),
  S("成妙功德，具大慈悲，於一身心，現千手眼，",
    "You perfected wondrous merit and are full of great kindness and compassion; in one body and mind you "
    "show a thousand hands and eyes,"),
  S("照見法界，護持眾生，今發廣大道心，教持圓滿神咒，",
    "watching over the Dharma realm and protecting beings, leading them to a vast resolve for the Way and "
    "teaching them to hold the perfect, complete mantra,"),
  S("永離惡道，得生佛前。", "so that they leave the evil paths forever and are born in the presence of the buddhas."),
  S("無間重愆，纏身惡疾，莫能救濟，悉使消除。",
    "Grave offenses that lead to the unceasing hell, and terrible illnesses that bind the body, which nothing "
    "else can cure, you cause to vanish entirely."),
  S("三昧辯才，現身求願，皆令果遂，決定無疑。",
    "Samādhi, eloquence and the wishes of this present life you bring to fruition, beyond any doubt."),
  S("能使速獲三乘，早登佛地。", "You let us swiftly attain the three vehicles and soon reach the ground of buddhahood."),
  S("威神之力，歎莫能窮，故我一心，歸命頂禮。",
    "Your majestic power can never be praised enough; therefore with one mind we take refuge and bow."),
  S("一心頂禮，本師釋迦牟尼世尊。", "With one mind we bow to our original teacher, Śākyamuni, the World-Honored One."),
  S("一心頂禮，西方極樂世界阿彌陀世尊。",
    "With one mind we bow to Amitābha, the World-Honored One of the Western Land of Ultimate Bliss."),
  S("一心頂禮，過去無量億劫千光王靜住世尊。",
    "With one mind we bow to the World-Honored One King of a Thousand Lights Abiding in Stillness, of "
    "countless hundreds of millions of kalpas past."),
  S("一心頂禮，過去九十九億殑伽沙諸佛世尊。",
    "With one mind we bow to the World-Honored Buddhas of former times, countless as the sand grains in "
    "ninety-nine koṭis of Ganges rivers."),
  S("一心頂禮，過去無量劫正法明世尊。",
    "With one mind we bow to the World-Honored One Bright True Dharma, of countless kalpas past."),
  S("一心頂禮，十方一切諸佛世尊。", "With one mind we bow to every World-Honored Buddha in every direction."),
  S("一心頂禮，賢劫千佛，三世一切諸佛世尊。",
    "With one mind we bow to the thousand buddhas of the Auspicious Eon and to all buddhas, world-honored "
    "ones, of past, present and future."),
  S("一心頂禮，廣大圓滿無礙大悲心大陀羅尼神妙章句。",
    "With one mind we bow to the wondrous phrases of the Great Dhāraṇī of the Mind of Great Compassion, "
    "vast, perfect and unhindered."),
  S("一心頂禮，觀音所說諸陀羅尼，及十方三世一切尊法。",
    "With one mind we bow to every dhāraṇī Avalokiteśvara has taught, and to the whole revered Dharma "
    "in every place and every age."),
  S("一心頂禮，千手千眼，大慈大悲，觀世音自在菩薩摩訶薩。",
    "With one mind we bow to Avalokiteśvara, the Sovereign Bodhisattva-Mahāsattva of a thousand hands and a "
    "thousand eyes, of great kindness and great compassion."),
  S("一心頂禮，大勢至菩薩摩訶薩。", "With one mind we bow to Mahāsthāmaprāpta Bodhisattva-Mahāsattva."),
  S("一心頂禮，總持王菩薩摩訶薩。", "With one mind we bow to the Bodhisattva-Mahāsattva King of Dhāraṇīs."),
  S("一心頂禮，日光菩薩、月光菩薩摩訶薩。",
    "With one mind we bow to the Bodhisattva-Mahāsattvas Sunlight and Moonlight."),
  S("一心頂禮，寶王菩薩、藥王菩薩、藥上菩薩摩訶薩。",
    "With one mind we bow to the Bodhisattva-Mahāsattvas Jewel King, Medicine King and Supreme Medicine."),
  S("一心頂禮，華嚴菩薩、大莊嚴菩薩、寶藏菩薩摩訶薩。",
    "With one mind we bow to the Bodhisattva-Mahāsattvas Flower Garland, Great Adornment and Jewel Treasury."),
  S("一心頂禮，德藏菩薩、金剛藏菩薩、虛空藏菩薩摩訶薩。",
    "With one mind we bow to the Bodhisattva-Mahāsattvas Virtue Treasury, Vajra Treasury and Space Treasury."),
  S("一心頂禮，彌勒菩薩、普賢菩薩、文殊師利菩薩摩訶薩。",
    "With one mind we bow to the Bodhisattva-Mahāsattvas Maitreya, Samantabhadra and Mañjuśrī."),
  S("一心頂禮，十方三世一切菩薩摩訶薩。",
    "With one mind we bow to every bodhisattva-mahāsattva, in every place and every age."),
  S("一心頂禮，摩訶迦葉，無量無數大聲聞僧。",
    "With one mind we bow to Mahākāśyapa and the numberless great śrāvaka monks."),
  S("一心頂禮，闡天台教觀，四明尊者法智大師。",
    "With one mind we bow to the Venerable of Siming, Great Master Fazhi, who expounded the Tiantai teaching "
    "and contemplation.",
    "Fazhi is 知禮 (960–1028), who compiled this repentance."),
  S("一心代為，善吒梵摩，瞿婆伽天子，護世四王，",
    "With one mind, on behalf of Brahmā Sahāṃpati, the deva Gopaka, the four world-guardian kings,"),
  S("天龍八部，童目天女，虛空神，江海神，",
    "the eight classes of devas and nāgas, the deva maiden Youthful Eyes, the spirits of space and of rivers and seas,"),
  S("泉源神，河沼神，藥草樹林神，舍宅神，",
    "the spirits of springs, of streams and ponds, of herbs, trees and forests, and of houses,"),
  S("水神，火神，風神，土神，山神，地神，",
    "the spirits of water, fire, wind, soil, mountains and land,"),
  S("宮殿神等，及守護持咒，一切天龍鬼神，",
    "the spirits of palaces and the rest, and every deva, nāga, ghost and spirit that protects those who keep the mantra,"),
  S("各及眷屬，頂禮三寶。", "each with their retinue, we bow to the Three Jewels."),
  S("經云：若有比丘、比丘尼、優婆塞、優婆夷、童男、童女，欲誦持者，",
    "The sūtra says: “If monks, nuns, laymen, laywomen, boys or girls wish to recite and uphold it,"),
  S("於諸眾生，起慈悲心，先當從我，發如是願：",
    "let them arouse kindness and compassion toward all beings, and first make these vows after me:”"),
  S("南無大悲觀世音，願我速知一切法。", "Homage to Great Compassion Avalokiteśvara: may I swiftly know all dharmas."),
  S("南無大悲觀世音，願我早得智慧眼。", "Homage to Great Compassion Avalokiteśvara: may I soon gain the eye of wisdom."),
  S("南無大悲觀世音，願我速度一切眾。", "Homage to Great Compassion Avalokiteśvara: may I swiftly deliver all beings."),
  S("南無大悲觀世音，願我早得善方便。", "Homage to Great Compassion Avalokiteśvara: may I soon gain skillful means."),
  S("南無大悲觀世音，願我速乘般若船。",
    "Homage to Great Compassion Avalokiteśvara: may I swiftly board the ship of prajñā."),
  S("南無大悲觀世音，願我早得越苦海。",
    "Homage to Great Compassion Avalokiteśvara: may I soon cross over the ocean of suffering."),
  S("南無大悲觀世音，願我速得戒定道。",
    "Homage to Great Compassion Avalokiteśvara: may I swiftly gain the path of precepts and meditation."),
  S("南無大悲觀世音，願我早登涅槃山。",
    "Homage to Great Compassion Avalokiteśvara: may I soon climb the mountain of nirvāṇa."),
  S("南無大悲觀世音，願我速會無為舍。",
    "Homage to Great Compassion Avalokiteśvara: may I swiftly reach the house of the unconditioned."),
  S("南無大悲觀世音，願我早同法性身。",
    "Homage to Great Compassion Avalokiteśvara: may I soon become one with the Dharma-nature body."),
  S("我若向刀山，刀山自摧折。", "Should I go toward the mountain of knives, it shatters of itself."),
  S("我若向火湯，火湯自枯竭。", "Should I go toward the fire and boiling cauldrons, they dry up of themselves."),
  S("我若向地獄，地獄自消滅。", "Should I go toward the hells, they disappear of themselves."),
  S("我若向餓鬼，餓鬼自飽滿。", "Should I go toward the hungry ghosts, they become sated of themselves."),
  S("我若向修羅，惡心自調伏。", "Should I go toward the asuras, their malice subsides of itself."),
  S("我若向畜生，自得大智慧。", "Should I go toward the animals, they gain great wisdom of themselves."),
  S("南無觀世音菩薩", "Homage to Avalokiteśvara Bodhisattva.", "Chanted ten times; the count varies.", repeat=10),
  S("南無阿彌陀佛", "Homage to Amitābha Buddha.", "Chanted ten times; the count varies.", repeat=10),
  S("觀世音菩薩白佛言：世尊！若諸眾生，誦持大悲神咒，墮三惡道者，我誓不成正覺。",
    "Avalokiteśvara Bodhisattva said to the Buddha: “World-Honored One, if any being who recites and upholds "
    "the mantra of great compassion should fall into the three evil paths, I vow not to attain perfect awakening."),
  S("誦持大悲神咒，若不生諸佛國者，我誓不成正覺。",
    "If anyone who recites and upholds the mantra of great compassion is not born in a buddha land, I vow not "
    "to attain perfect awakening."),
  S("誦持大悲神咒，若不得無量三昧辯才者，我誓不成正覺。",
    "If anyone who recites and upholds the mantra of great compassion does not gain boundless samādhi and "
    "eloquence, I vow not to attain perfect awakening."),
  S("誦持大悲神咒，於現在生中，一切所求，若不果遂者，不得為大悲心陀羅尼也。",
    "If anyone who recites and upholds the mantra of great compassion does not have all their wishes in this "
    "life fulfilled, it cannot be the Dhāraṇī of the Mind of Great Compassion.”"),
  S("乃至說是語已，於眾會前，合掌正住，",
    "Having spoken these words, he stood upright before the assembly with palms joined,"),
  S("於諸眾生，起大悲心，開顏含笑，",
    "aroused great compassion toward all beings, and with a smiling face"),
  S("即說如是廣大圓滿無礙大悲心大陀羅尼神妙章句，陀羅尼曰：",
    "spoke the wondrous phrases of this Great Dhāraṇī of the Mind of Great Compassion, vast, perfect and "
    "unhindered. The dhāraṇī says:"),
]
P1_PAIRS = [("徧", "pian"), ("音樂", "yin yue"), ("阿彌陀", "o mi tuo"), ("殑伽沙", "jing qie sha"),
            ("寶藏", "bao zang"), ("德藏", "de zang"), ("金剛藏", "jin gang zang"), ("虛空藏", "xu kong zang"),
            ("迦葉", "jia she"), ("優婆塞", "you po se"), ("調伏", "tiao fu")]
P1_BASIS = (LIT + ". The service of 知禮's " + T1950 + " (sections 4-8: offering, invitation, praise, homage, "
            "vows and the mantra's preface) in its modern liturgical form, which differs from T1950: 一切恭敬 "
            "(T1950 恭謹); the invitations 一心奉請，南無… become 一心頂禮… and are followed by 一心頂禮闡天台教觀四明"
            "尊者法智大師 (honouring 知禮) and 一心代為…頂禮三寶 for the devas; the verse 我此香華徧十方… (from 智顗's "
            "法華三昧懺儀) follows the offering; 願此香花雲徧滿 (T1950 香華雲遍滿); 今發廣大道心 (T1950 令發); 辯才 (T1950 辨才); 無礙 (T1950 無閡); 咒 "
            "(T1950 呪); 火湯自枯竭 / 地獄自消滅 (T1950 has 消滅 and 枯竭 swapped); 南無觀世音菩薩 and 南無阿彌陀佛 "
            "are chanted ten times each. The 大悲咒 itself is the separate text great_compassion_mantra.")

V("great_compassion_repentance_1", "大悲懺（一）供養、禮讚、發願",
  "Great Compassion Repentance I: Offering, Homage and Vows",
  ["大悲懺", "千手千眼大悲懺", "千手千眼大悲懺儀軌", "大悲懺法"], P1, P1_BASIS,
  canon={"canon": "T1950", "translator_zh": "知禮 (compiler)"}, pairs=P1_PAIRS)

P2 = [
  S("觀世音菩薩說此咒已，大地六變震動，天雨寶華，繽紛而下，",
    "When Avalokiteśvara Bodhisattva had spoken this mantra, the great earth shook in six ways and the heavens "
    "rained down jeweled flowers in profusion."),
  S("十方諸佛，悉皆歡喜，天魔外道，恐怖毛豎，",
    "The buddhas of the ten directions all rejoiced, while the heavenly māras and followers of other paths "
    "were terrified, their hair standing on end."),
  S("一切眾會，皆獲果證。", "Everyone in the assembly attained some fruit of realization:"),
  S("或得須陀洹果，或得斯陀含果，或得阿那含果，",
    "some attained the fruit of stream-entry, some of once-return, some of non-return,"),
  S("或得阿羅漢果，或得一地、二地、三、四、五地，",
    "some attained arhatship, and some reached the first or second bhūmi, or the third, fourth or fifth,"),
  S("乃至十地者，無量眾生，發菩提心。",
    "up to the tenth, and beings beyond number aroused the bodhi mind."),
  S("我及眾生，無始常為三業六根，重罪所障，",
    "From time without beginning, I and all beings have been hindered by heavy offenses of the three kinds "
    "of karma and the six sense faculties;"),
  S("不見諸佛，不知出要，但順生死，不知妙理。",
    "we did not see the buddhas, did not know the way out, only followed birth and death, and did not know "
    "the wondrous truth."),
  S("我今雖知，猶與眾生，同為一切重罪所障。",
    "Though I now know it, together with all beings I am still obstructed by every grave offense."),
  S("今對觀音，十方佛前，普為眾生，皈命懺悔。",
    "Now, in the presence of Avalokiteśvara and of the buddhas in every direction, for the sake of all "
    "beings, I take refuge and repent."),
  S("惟願加護，令障消滅。", "May you protect us and make these obstructions vanish."),
  S("普為四恩三有，法界眾生，",
    "On behalf of the four to whom we owe kindness, the three realms of existence and all beings of the Dharma realm,"),
  S("悉願斷除三障，皈命懺悔。", "may the three obstructions all be cut off: we take refuge and repent."),
  S("我與眾生，無始來今，由愛見故，內計我人，外因惡友，",
    "I and all beings, from beginningless time until now, through craving and views, reckoned self and other "
    "within and followed bad friends without."),
  S("不隨喜他一毫之善，唯徧三業，廣造眾罪，",
    "We did not rejoice in even a hair's breadth of others' good, but through all three karmas committed "
    "many offenses;"),
  S("事雖不廣，惡心徧布，晝夜相續，無有間斷，",
    "even when the deeds were small, the evil intent spread everywhere, continuing day and night without a break."),
  S("覆諱過失，不欲人知，不畏惡道，無慚無愧，撥無因果。",
    "We hid our faults, not wanting others to know; we did not fear the evil paths, had no shame or remorse, "
    "and denied cause and effect."),
  S("故於今日，深信因果，生重慚愧，生大怖畏，",
    "Therefore today we deeply believe in cause and effect, and feel deep shame, remorse and great fear."),
  S("發露懺悔，斷相續心，發菩提心，斷惡修善，",
    "We reveal and repent, cut off the mind that keeps on in wrong, arouse the bodhi mind, stop evil and "
    "cultivate good,"),
  S("勤策三業，翻昔重過，隨喜凡聖一毫之善，",
    "diligently train body, speech and mind, overturn the grave faults of the past, and rejoice in the "
    "smallest good of ordinary and holy beings."),
  S("念十方佛，有大福慧，能救拔我，及諸眾生，",
    "We recall that the buddhas of the ten directions have great merit and wisdom and can rescue us and all beings,"),
  S("從二死海，置三德岸。",
    "bringing us from the sea of the two kinds of death to the shore of the three virtues."),
  S("從無始來，不知諸法本性空寂，廣造眾惡。",
    "From time without beginning we were unaware that all dharmas are by nature empty and still, and so "
    "did much evil."),
  S("今知空寂，為求菩提，為眾生故，廣修諸善，徧斷眾惡。",
    "Now that we know this emptiness and stillness, to seek bodhi and for the sake of beings, we cultivate "
    "every good and cut off every evil."),
  S("唯願觀音，慈悲攝受。", "May Avalokiteśvara compassionately receive us."),
  S("至心懺悔：弟子眾等，原與法界一切眾生，",
    "With utmost sincerity we repent. We disciples, and all beings throughout the Dharma realm,"),
  S("現前一心，本具千法，皆有神力，及以智明，",
    "have this present single mind, which inherently holds a thousand dharmas, with spiritual power and wise clarity,"),
  S("上等佛心，下同含識。",
    "equal above to the mind of the buddhas and the same below as all sentient beings."),
  S("無始闇動，障此靜明，觸事昏迷，舉心縛著，",
    "Since beginningless time dark stirrings have veiled this still clarity; we are confused by whatever we "
    "meet, and every thought binds us."),
  S("平等法中，起自他想，愛見為本，身口為緣，",
    "Within the Dharma of equality we imagined self and other; with craving and views as the root and body "
    "and speech as conditions,"),
  S("於諸有中，無罪不造，十惡五逆，謗法謗人，",
    "there is no offense we did not commit in all realms of existence: the ten evils and five heinous acts, "
    "slandering the Dharma and slandering others,"),
  S("破戒破齋，毀塔壞寺，偷僧祇物，污淨梵行，",
    "breaking precepts and fasts, destroying stūpas and temples, stealing the property of the Saṅgha, "
    "defiling pure conduct,"),
  S("侵損常住飲食財物。千佛出世，不通懺悔。",
    "and misusing the monastery's food and goods. Though a thousand buddhas appear in the world, such deeds "
    "find no repentance."),
  S("如是等罪，無量無邊，捨茲形命，合墮三途，備嬰萬苦。",
    "Such offenses are measureless and boundless; leaving this body and life we deserve to fall into the "
    "three evil paths and undergo every suffering."),
  S("復於現世，眾惱交煎，或惡疾縈纏，他緣逼迫，",
    "And in this life too we are scorched by many afflictions, entangled by terrible illness or pressed by "
    "outer conditions,"),
  S("障於道法，不得熏修。", "obstructed in the Way and unable to practice."),
  S("今遇大悲圓滿神咒，速能滅除如斯罪障，",
    "Now we have met the perfect mantra of great compassion, which can swiftly remove such offenses and obstructions,"),
  S("故於今日，至心誦持，歸向觀世音菩薩，及十方大師，",
    "so today we recite and keep it with utmost sincerity, turning to Avalokiteśvara Bodhisattva and to the "
    "great masters in all directions."),
  S("發菩提心，修真言行，與諸眾生，發露眾罪，求乞懺悔，畢竟消除。",
    "We arouse the bodhi mind and practice the way of mantra; together with all beings we reveal our many "
    "offenses and ask to repent, that they be wholly removed."),
  S("唯願大悲觀世音菩薩摩訶薩，千手護持，千眼照見，",
    "May Avalokiteśvara Bodhisattva-Mahāsattva of Great Compassion guard us with a thousand hands and look "
    "upon us with a thousand eyes,"),
  S("令我等內外障緣寂滅，自他行願圓成，",
    "so that our inner and outer obstructing conditions are stilled and the vows and practice of ourselves "
    "and others are fulfilled;"),
  S("開本見知，制諸魔外，三業精進，修淨土因，",
    "so that we open our original knowing and seeing, subdue all māras and outsiders, are diligent in body, "
    "speech and mind, and cultivate the causes of the Pure Land,"),
  S("至捨此身，更無他趣，決定得生阿彌陀佛極樂世界，",
    "so that on leaving this body we go nowhere else, but are surely born in Amitābha Buddha's Land of "
    "Ultimate Bliss,"),
  S("親承供養大悲觀音，具諸總持，廣度群品，皆出苦輪，同到智地。",
    "there to serve and make offerings to Great Compassion Avalokiteśvara in person, master all dhāraṇīs and "
    "widely deliver all kinds of beings, so that all escape the turning wheel of suffering and arrive "
    "together at the stage of wisdom."),
  S("懺悔發願已，皈命禮三寶。", "Having repented and made vows, we take refuge in and bow to the Three Jewels."),
]
P2_PAIRS = [("徧", "pian"), ("阿那含", "o na han"), ("阿羅漢", "o luo han"), ("阿彌陀", "o mi tuo"),
            ("縛著", "fu zhuo"), ("真言行", "zhen yan heng"), ("行願", "heng yuan")]
P2_BASIS = (LIT + ". Sections 8-9 of " + T1950 + " (the sūtra passage after the mantra and the repentance) in "
            "modern liturgical form. Additions to T1950: the passages 我及眾生…皈命懺悔, 惟願加護令障消滅, 我與眾生…"
            "徧斷眾惡 and 唯願觀音慈悲攝受 (from 智顗's 法華三昧懺儀 / 知禮's ten-mind repentance). Variants: 弟子眾"
            "等 (T1950 比丘等); 毛豎 (T1950 竪); 如斯罪障 (T1950 如是); FGS 原與法界 (T1950 與法界; FGS pinyin yuan); 三途 (T1950 三塗); 唯願 at the vow; 皈 "
            "for 歸 in 皈命.")

V("great_compassion_repentance_2", "大悲懺（二）懺悔、發願", "Great Compassion Repentance II: Repentance and Vows",
  ["大悲懺"], P2, P2_BASIS, canon={"canon": "T1950", "translator_zh": "知禮 (compiler)"}, pairs=P2_PAIRS)

V("great_compassion_repentance_3", "大悲懺（三）三寶聖號", "Great Compassion Repentance III: Homage to the Three Jewels",
  ["南無十方佛", "大悲懺"], [
  S("南無十方佛", "Homage to all buddhas in every direction."),
  S("南無十方法", "Homage to the Dharma in every direction."),
  S("南無十方僧", "Homage to the Saṅgha in every direction."),
  S("南無本師釋迦牟尼佛", "Homage to our original teacher, Śākyamuni Buddha."),
  S("南無阿彌陀佛", "Homage to Amitābha Buddha."),
  S("南無千光王靜住佛", "Homage to the Buddha King of a Thousand Lights Abiding in Stillness."),
  S("南無廣大圓滿無礙大悲心大陀羅尼", "Homage to the Great Dhāraṇī of the Mind of Great Compassion, vast, perfect and unhindered."),
  S("南無千手千眼觀世音菩薩", "Homage to Avalokiteśvara Bodhisattva of a thousand hands and a thousand eyes."),
  S("南無大勢至菩薩", "Homage to Mahāsthāmaprāpta Bodhisattva."),
  S("南無總持王菩薩", "Homage to the Bodhisattva King of Dhāraṇīs.",
    "The whole block is chanted three times (circumambulation)."),
 ], LIT + ". " + T1950 + " (after 懺悔發願已，歸命禮三寶: 次當如法旋遶，或三或七), with 無礙 for 無閡. The block is "
    "chanted three times, so programs list this text three times.",
  canon={"canon": "T1950", "translator_zh": "知禮 (compiler)"}, pairs=[("阿彌陀", "o mi tuo")])

V("great_compassion_repentance_4", "大悲懺（四）回向聖號", "Great Compassion Repentance IV: Closing Homages",
  ["南無大乘常住三寶", "南無莊嚴無上佛菩提"], [
  S("南無大乘常住三寶", "Homage to the ever-abiding Three Jewels of the Mahāyāna.", "Chanted three times.", repeat=3),
  S("南無莊嚴無上佛菩提", "Homage to the adornment of the Buddha's unsurpassed bodhi.",
    "Chanted three times, after the dedication (宣讀文疏) is read aloud.", repeat=3),
 ], LIT + ". Not in T1950. Between the two homages the officiant reads the dedication (宣讀文疏), which is "
    "not a fixed text.")

V("avalokitesvara_praise", "聖觀自在讚", "Praise of Holy Avalokiteśvara", ["聖觀自在讚", "聖觀自在"], [
  S("聖觀自在，古佛垂形，", "Holy Avalokiteśvara is the form an ancient buddha takes;"),
  S("一千手眼展慈心，九界拔沉淪。",
    "with a thousand hands and eyes the kind heart unfolds and lifts the drowning from the nine realms."),
  S("神咒功深，萬善悉駢臻。", "The mantra's merit is deep; ten thousand blessings all arrive together."),
  S("南無施無畏菩薩摩訶薩", "Homage to the Bodhisattva-Mahāsattva Giver of Fearlessness.", "Chanted three times.", repeat=3),
 ], LIT + ". A slow sung praise (讚) that closes the FGS Great Compassion Repentance. Not found in the local "
    "CBETA sources.", category="verse")
