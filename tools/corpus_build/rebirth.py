from lib import emit, S
from readings import derive
L = [
 ("南無阿彌多婆夜", "na mo a mi duo po ye", "namo amitābhāya", "Homage to Amitābha (Infinite Light),"),
 ("哆他伽多夜", "duo ta qie duo ye", "tathāgatāya", "the Tathāgata (Thus-Come One)."),
 ("哆地夜他", "duo di ye ta", "tadyathā", "'Thus:'"),
 ("阿彌利都婆毗", "a mi li du po pi", "amṛtodbhave", "Interpretive: 'O source of the deathless (amṛta, ambrosia)!'"),
 ("阿彌利哆．悉耽婆毗", "a mi li duo xi dan po pi", "amṛta-siddhaṃbhave", "Interpretive: 'O you who are born of perfected ambrosia!'"),
 ("阿彌唎哆．毗迦蘭帝", "a mi li duo pi jia lan di", "amṛta-vikrānte", "Interpretive: 'O you whose stride is deathless!'"),
 ("阿彌唎哆．毗迦蘭多", "a mi li duo pi jia lan duo", "amṛta-vikrānta-", "Interpretive: 'O deathless stride…'"),
 ("伽彌膩", "qie mi ni", "-gāmine", "Interpretive: '…going (through)…'"),
 ("伽伽那", "qie qie na", "gagana-", "Interpretive: '…the sky (all of space)…'"),
 ("枳多迦利", "zhi duo jia li", "-kīrti-kare", "Interpretive: '…spreading glory!'"),
 ("娑婆訶", "suo po he", "svāhā", "'Svāhā!' A closing exclamation of offering ('so be it')."),
]
readings = derive([(z, p) for z, p, *_ in L])
emit("rebirth_mantra", {"zh": "往生咒", "en": "Rebirth Mantra (Pure Land Dhāraṇī)"},
     ["往生咒", "往生淨土神咒", "拔一切業障根本得生淨土陀羅尼", "Amitabha Pure Land Rebirth Dharani"], "mantra",
     {"canon": "T0368", "translator_zh": "求那跋陀羅",
      "text_basis": "Modern liturgical text (佛門必備課誦本 / 禪門日誦 tradition), one segment per printed phrase. This 阿彌利都婆毗 spelling is the one in CBETA Pure Land commentaries (e.g. X0424 阿彌陀經疏鈔). The Ming J19nB044 and T0368 spellings differ (曩謨, 跢, 阿彌唎都婆毘, …) but are read nearly the same way. Usually chanted three times as a whole after the Amitābha Sūtra."},
     {"en": {"translator": "AI draft (Claude) for sutra-companion: Sanskrit (IAST) restoration following the standard reconstruction (namo amitābhāya tathāgatāya tadyathā amṛtodbhave …); glosses are interpretive; unreviewed",
             "source": "original draft for sutra-companion; tr.en is a phonetic Sanskrit restoration (not a translation), note.en is an interpretive gloss",
             "license": "draft", "status": "draft"}},
     [S(z, i, g) for z, _, i, g in L], readings=readings)
