"""Additional chants in the photographed book. See data/corpus_src/test1219/pages.md.

The shared sutra, mantra and verses keep their existing segment IDs and translations.
programs.py supplies this book's variant readings and spellings for those texts.
"""
from lib import S, emit

DRAFT = {"en": {
    "translator": "AI draft (OpenAI), unreviewed",
    "source": "Draft from the photographed Chinese. Mantras are captioned where present.",
    "license": "draft", "status": "draft",
}}


def chant(tid, zh, en, pages, segments, *, category="liturgy", aliases=(), readings=None):
    source = {"text_basis": f"Photographed chant book, {'pp.' if '–' in pages else 'p.'} {pages} "
                            "(data/corpus_src/test1219/pages.md)."}
    emit(tid, {"zh": zh, "en": en}, list(aliases), category, source, DRAFT, segments, readings=readings)


AMITABHA = {"阿彌陀": "o mi tuo"}

# 念佛課誦程序, pp. 1–27
chant("rebirth_preface", "佛說阿彌陀經結題、往生咒題", "Closing and Mantra Titles", "18", [
    dict(S("佛說阿彌陀經", "The Amitābha Sutra, Spoken by the Buddha."), optional=True),
    dict(S("拔一切業障根本得生淨土陀羅尼",
           "Dhāraṇī for uprooting all karmic obstacles and attaining birth in the Pure Land."), optional=True),
], readings=AMITABHA)

chant("amitabha_recitation", "稱誦彌陀聖號", "Recitation of Amitābha’s Name", "20", [
    S("南無西方極樂世界大慈大悲阿彌陀佛",
      "Homage to Amitābha Buddha of the Western Land of Ultimate Bliss, of great kindness and compassion."),
    S("南無阿彌陀佛", "Homage to Amitābha Buddha.",
      "The book calls for a hundred or a thousand recitations before the shorter form.", repeat=100),
    S("阿彌陀佛", "Amitābha Buddha.", "Repeat as the leader directs.", repeat=10),
], readings=AMITABHA)

chant("bowing_vows", "拜願", "Bows and Vows", "21–22", [
    S("南無阿彌陀佛", "Homage to Amitābha Buddha.", repeat=2),
    S("南無觀世音菩薩", "Homage to Avalokiteśvara Bodhisattva.", repeat=2),
    S("南無大勢至菩薩", "Homage to Mahāsthāmaprāpta Bodhisattva.", repeat=2),
    S("南無清淨大海眾菩薩", "Homage to the bodhisattvas of the pure, ocean-wide assembly.", repeat=2),
], readings=AMITABHA)

chant("pure_land_prayer", "淨土文", "Prayer for Birth in the Pure Land", "22–24", [
    S("一心歸命，極樂世界，阿彌陀佛。", "With one mind I take refuge in Amitābha Buddha of the Land of Ultimate Bliss."),
    S("願以淨光照我，慈誓攝我。", "May your pure light shine on me and your compassionate vow embrace me."),
    S("我今正念，稱如來名，為菩提道，求生淨土。",
      "Mindfully I now recite the Tathāgata’s name. For the sake of awakening I seek birth in the Pure Land."),
    S("佛昔本誓，若有眾生，欲生我國，志心信樂，乃至十念，若不生者，不取正覺。",
      "Long ago the Buddha vowed, “If beings who wish to be born in my land, with sincere faith and joy, "
      "think of me even ten times and are not born there, may I never attain perfect awakening.”"),
    S("以此念佛因緣，得入如來，大誓海中。",
      "Through this mindfulness of the Buddha, may I enter the great ocean of the Tathāgata’s vows."),
    S("承佛慈力，眾罪消滅，善根增長。",
      "Through the power of the Buddha’s compassion, may my offenses dissolve and my roots of goodness grow."),
    S("若臨命終，自知時至，身無病苦，心不貪戀，意不顛倒，如入禪定。",
      "At the end of life, may I know my time has come, free of pain, craving and confusion, as if entering meditation."),
    S("佛及聖眾，手執金台，來迎接我。", "May the Buddha and the holy assembly come to welcome me, bearing a golden dais."),
    S("於一念頃，生極樂國。", "In a single thought, may I be born in the Land of Ultimate Bliss."),
    S("花開見佛，即聞佛乘，頓開佛慧，", "As the lotus opens, may I see the Buddha, hear the teaching of the Buddha Vehicle and awaken at once to the Buddha’s wisdom."),
    S("廣度眾生，滿菩提願。", "May I liberate countless beings and fulfill my vow of awakening."),
], aliases=["一心歸命極樂世界", "一心皈命極樂世界"], readings={**AMITABHA, "信樂": "xin yao"})

chant("ten_directions_homage", "十方三世一切佛", "Homage to All Buddhas", "24–25", [
    S("十方三世一切佛，一切菩薩摩訶薩，摩訶般若波羅蜜。",
      "All buddhas of the ten directions and the three times, all bodhisattva-mahāsattvas, the great perfection of wisdom."),
])

chant("vow_completion", "情與無情，同圓種智", "Conclusion of the Verse of Vows", "25", [
    S("情與無情，同圓種智。", "May the sentient and the insentient together perfect the wisdom of all things."),
], category="verse", readings={"種智": "zhong zhi"})

chant("pure_land_dedication", "回向偈（願生西方淨土中）", "Dedication for Birth in the Western Pure Land", "27", [
    S("願生西方淨土中，九品蓮花為父母。", "May I be born in the Western Pure Land, with a lotus of the nine grades as my parents."),
    S("花開見佛悟無生，不退菩薩為伴侶。", "As the lotus opens, may I see the Buddha, realize non-arising and have bodhisattvas who never turn back as companions."),
], category="verse", aliases=["回向偈", "願生西方淨土中"])

# The Three Refuges on p. 60 are followed by a different dedication.
chant("compassion_dedication", "回向偈（慈悲喜捨遍法界）", "Dedication of Loving-Kindness and Compassion", "61", [
    S("慈悲喜捨遍法界，", "May loving-kindness, compassion, joy and equanimity pervade the Dharma realm."),
    S("惜福結緣利人天，", "May we cherish our blessings and form bonds that benefit humans and devas."),
    S("禪淨戒行平等忍，", "May we practice meditation, Pure Land cultivation and the precepts with impartiality and patience."),
    S("慚愧感恩大願心。", "With remorse and gratitude, may we resolve to fulfill great vows."),
], category="verse", aliases=["回向偈", "慈悲喜捨遍法界"], readings={"戒行": "jie heng"})

# 上供文 and the two following sections, pp. 90–96
chant("offering_invocation", "上供文（靈山會）", "Invocation of the Vulture Peak Assembly", "90", [
    S("南無靈山會上佛菩薩", "Homage to the buddhas and bodhisattvas assembled on Vulture Peak.", repeat=3),
])

names = [
    ("常住十方佛", "the ever-abiding buddhas of the ten directions"),
    ("常住十方法", "the ever-abiding Dharma of the ten directions"),
    ("常住十方僧", "the ever-abiding Sangha of the ten directions"),
    ("本師釋迦牟尼佛", "our original teacher, Śākyamuni Buddha"),
    ("消災延壽藥師佛", "the Medicine Buddha, who dispels calamities and prolongs life"),
    ("極樂世界阿彌陀佛", "Amitābha Buddha of the Land of Ultimate Bliss"),
    ("當來下生彌勒尊佛", "the revered Maitreya Buddha, who will descend into this world"),
    ("十方三世一切諸佛", "all buddhas of the ten directions and the three times"),
    ("大智文殊師利菩薩", "Mañjuśrī Bodhisattva of great wisdom"),
    ("大行普賢菩薩", "Samantabhadra Bodhisattva of great practice"),
    ("大悲觀世音菩薩", "Avalokiteśvara Bodhisattva of great compassion"),
    ("大勢至菩薩", "Mahāsthāmaprāpta Bodhisattva"),
    ("清淨大海眾菩薩", "the bodhisattvas of the pure, ocean-wide assembly"),
    ("大願地藏王菩薩", "Kṣitigarbha Bodhisattva of great vows"),
    ("護法諸天菩薩", "the heavenly bodhisattvas who protect the Dharma"),
    ("伽藍聖眾菩薩", "the holy assembly of bodhisattvas who guard the monastery"),
    ("佛光星雲菩薩", "Fo Guang’s Hsing Yun Bodhisattva"),
    ("歷代祖師菩薩", "the ancestral teachers and bodhisattvas of every generation"),
]
chant("offering_homages", "上供文", "Homages Before the Offering", "90–93", [
    S("南無" + name, f"Homage to {en}.", repeat=3) for name, en in names
], readings={**AMITABHA, "大行": "da heng", "彌勒": "mi le", "地藏": "di zang"})

chant("food_transformation_mantra", "變食真言", "Food Transformation Mantras", "94", [
    S("曩謨薩嚩怛他誐多。嚩嚧枳帝。唵。三跋囉。三跋囉。吽。",
      "Mantra for transforming food.", repeat=3),
    S("曩謨蘇嚕婆耶。怛他誐多耶。怛姪他。唵。蘇嚕。蘇嚕。鉢囉蘇嚕。鉢囉蘇嚕。娑婆訶。",
      "Sweet Dew Mantra.", repeat=3),
], category="mantra", readings={"誐": "ye", "唵": "an"})

chant("food_offering_verse", "變食真言（此食色香味）", "Food Offering Verse and Mantra", "95", [
    S("此食色香味。上供十方佛。中奉諸聖賢。下及六道品。",
      "We offer the color, fragrance and taste of this food to the buddhas of the ten directions, to sages and to beings of the six realms."),
    S("等施無差別。隨願皆飽滿。", "May all receive equally and be satisfied according to their wishes."),
    S("令今施者得。無量波羅蜜。", "May those who give today attain immeasurable perfections."),
    S("三德六味。供佛及僧。法界有情。普同供養。",
      "We offer food of three virtues and six flavors to the Buddha and Sangha. May all beings in the Dharma realm join in this offering."),
    S("唵。誐誐曩。三婆嚩。伐日囉斛。", "Mantra of Universal Offering.", repeat=3),
], readings={"誐": "ye", "唵": "an"})

chant("heavenly_offering_praise", "天廚妙供讚", "Praise of the Heavenly Offering", "96", [
    S("天廚妙供，禪悅酥酡。", "Marvelous offerings from the heavenly kitchen, the joy of meditation like rich clarified butter."),
    S("戶唵蘇嚕薩哩嚩，怛他阿誐多，怛你也他，蘇嚕娑嚩訶。", "Mantra of the heavenly offering."),
    S("南無禪悅藏菩薩摩訶薩，摩訶般若波羅蜜。",
      "Homage to the great bodhisattva Treasury of Meditative Joy, and to the great perfection of wisdom."),
], category="verse", readings={"唵": "an", "阿": "o", "誐": "ye", "禪悅藏": "chan yue zang"})
