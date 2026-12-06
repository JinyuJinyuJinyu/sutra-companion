from lib import emit, S, DRAFT_EN
from readings import derive
LIT = "Modern Chinese liturgy (佛門必備課誦本 / 禪門日誦 tradition)"

def V(tid, zh_title, en_title, aliases, segs, basis, category="liturgy", pairs=(), canon=None):
    src = {"text_basis": basis}
    if canon: src.update(canon)
    emit(tid, {"zh": zh_title, "en": en_title}, aliases, category, src, {"en": dict(DRAFT_EN)}, segs,
         readings=derive(list(pairs)) if pairs else None)

V("lotus_pool_invocation", "南無蓮池海會佛菩薩", "Invocation of the Lotus-Pool Assembly", ["蓮池海會", "南無蓮池海會佛菩薩"], [
  S("南無蓮池海會佛菩薩", "Homage to the Buddhas and Bodhisattvas of the Lotus-Pool Ocean-wide Assembly.", "Chanted three times before the Amitābha Sutra.", repeat=3),
 ], LIT + "; attested in CBETA J19nB044 諸經日誦集要 (before the evening Amitābha Sutra).")

V("shurangama_invocation", "楞嚴讚", "Śūraṅgama Verse and Preface", ["楞嚴讚", "妙湛總持不動尊", "南無楞嚴會上佛菩薩"], [
  S("南無楞嚴會上佛菩薩", "Homage to the Buddhas and Bodhisattvas of the Śūraṅgama Assembly.", "Chanted three times.", repeat=3),
  S("妙湛總持不動尊，首楞嚴王世希有，", "O wondrously still, all-embracing, unmoving Honored One, the Śūraṅgama King, so rare in the world!"),
  S("銷我億劫顛倒想，不歷僧祇獲法身。", "You dissolve my upside-down thinking of a billion kalpas, so that I gain the Dharma body without passing through countless eons."),
  S("願今得果成寶王，還度如是恆沙眾，", "May I now attain the fruit and become a King of the Jewel, and return to save beings as countless as the Ganges' sands."),
  S("將此深心奉塵剎，是則名為報佛恩。", "I offer this deep resolve to lands as countless as dust motes; this is called repaying the Buddha's kindness."),
  S("伏請世尊為證明，五濁惡世誓先入，", "I humbly ask the World-Honored One to bear witness: I vow to be first to enter the evil world of the five turbidities."),
  S("如一眾生未成佛，終不於此取泥洹。", "As long as a single being has not become a Buddha, I will never enter nirvāṇa."),
  S("大雄大力大慈悲，希更審除微細惑，", "O Great Hero of great strength and great compassion, I pray you root out even my subtlest delusions,"),
  S("令我早登無上覺，於十方界坐道場。", "so that I may soon reach unsurpassed awakening and sit in the place of awakening throughout the ten directions."),
  S("舜若多性可銷亡，爍迦囉心無動轉。", "Even if the nature of emptiness itself could melt away, this vajra-firm mind would never waver."),
  S("南無常住十方佛，南無常住十方法，南無常住十方僧，", "Homage to the eternally abiding Buddhas, Dharma, and Sangha of the ten directions."),
  S("南無釋迦牟尼佛，南無佛頂首楞嚴，南無觀世音菩薩，南無金剛藏菩薩。", "Homage to Śākyamuni Buddha, to the Śūraṅgama of the Buddha's crown, to Guanshiyin Bodhisattva, and to Vajragarbha Bodhisattva."),
  S("爾時世尊，從肉髻中，涌百寶光，光中涌出，千葉寶蓮，", "At that time a light of a hundred jewels welled up from the crown of the World-Honored One's head, and from the light sprang a thousand-petaled jeweled lotus."),
  S("有化如來，坐寶華中，頂放十道，百寶光明，", "Seated in the jeweled flower was a manifested Tathāgata, whose crown sent forth ten rays of hundred-jeweled light."),
  S("一一光明，皆遍示現，十恆河沙，金剛密跡，擎山持杵，遍虛空界。", "Each ray revealed vajra-bearing guardian spirits as many as the sands of ten Ganges Rivers, holding up mountains and wielding pestles, filling all of space."),
  S("大眾仰觀，畏愛兼抱，求佛哀祐，一心聽佛，無見頂相，放光如來，宣說神咒。", "The great assembly gazed up in awe and love, seeking the Buddha's compassionate protection, and listened single-mindedly as the light-emitting Tathāgata above the invisible crown proclaimed the spiritual mantra."),
 ], LIT + ". The verse is Ānanda's hymn from the Śūraṅgama Sūtra, CBETA T19n0945 卷3. The preface 爾時世尊… is from 卷7, as in the liturgy, with 求佛哀祐 for Taishō 求佛恃怙. Both match CBETA J19nB044 諸經日誦集要, which precedes the 楞嚴咒 with them. Modern glyphs: 恆, 僧祇, 爍迦囉 (T945 爍迦囉; Ming 爍迦羅).",
 canon={"canon": "T0945", "translator_zh": "般剌蜜帝"},
 pairs=[("首楞嚴", "shou leng yan"), ("不歷僧祇", "bu li seng qi"), ("舜若多", "shun ruo duo"), ("爍迦囉", "shuo jia la"), ("泥洹", "ni huan"),
        ("肉髻", "rou ji"), ("涌", "yong"), ("擎山持杵", "qing shan chi chu"), ("塵剎", "chen cha"), ("審除", "shen chu"), ("哀祐", "ai you"),
        ("金剛藏", "jin gang zang"), ("無見頂相", "wu jian ding xiang"), ("還度", "huan du")])

V("pure_land_vow", "大慈菩薩發願偈", "Great Compassion Bodhisattva's Verse of Vows", ["發願文", "發願偈", "十方三世佛阿彌陀第一"], [
  S("十方三世佛，阿彌陀第一，九品度眾生，威德無窮極。", "Of all the Buddhas of the ten directions and three times, Amitābha is foremost, delivering beings through the nine grades of birth, with majestic virtue without limit."),
  S("我今大皈依，懺悔三業罪，凡有諸福善，至心用迴向。", "I now take refuge wholeheartedly and repent the wrongs of body, speech, and mind; whatever merit and good I have, I sincerely dedicate."),
  S("願同念佛人，感應隨時現，臨終西方境，分明在目前。", "May all who recite the Buddha's name together receive a response whenever it is needed, and at the end of life see the Western Land clearly before their eyes."),
  S("見聞皆精進，同生極樂國，見佛了生死，如佛度一切。", "May all who see or hear this practice with diligence and be born together in the Land of Ultimate Bliss; seeing the Buddha, may they end birth and death and, like the Buddha, save all beings."),
  S("無邊煩惱斷，無量法門修，誓願度眾生，總願成佛道。", "Endless afflictions I will cut off, countless Dharma gates I will practice; I vow to save all beings, and above all to attain the Buddha Way."),
  S("虛空有盡，我願無窮。", "Space may come to an end, but my vows are without end."),
 ], LIT + ". Verse by 大慈菩薩 (Song). Text as in CBETA J19nB044 諸經日誦集要 and J32nB277 雲棲法彙; 至心 follows Yunqi (J19: 志心, same reading). The Ming text repeats 虛空有盡，我願無窮 twice, and some books add 情與無情，同圓種智. Temples using the 淨土文 (稽首西方安樂國… / 一心皈命極樂世界…) instead need a separate text.",
 category="verse", pairs=[("見佛了生死", "jian fo liao sheng si")])

V("weituo_praise", "韋馱讚", "Praise of Skanda (Weituo)", ["韋馱讚", "韋馱天將"], [
  S("韋馱天將，菩薩化身，擁護佛法誓弘深，", "General Weituo of the heavens, a manifestation of a bodhisattva, whose vow to protect the Buddha's Dharma is vast and deep,"),
  S("寶杵鎮魔軍，功德難倫，祈禱副群心。", "subdues the armies of Māra with the jeweled vajra-pestle; incomparable in merit, Weituo answers the prayers of all hearts."),
  S("南無普眼菩薩摩訶薩", "Homage to the Bodhisattva Mahāsattva Universal Eye.", "Chanted three times. Some books have 南無護法韋馱尊天菩薩.", repeat=3),
 ], LIT + ". Text as in CBETA J32nB277 雲棲法彙 (Yunqi Zhuhong), which ends with 南無普眼菩薩; modern books add 摩訶薩. Closes the morning service in many temples.",
 category="verse", pairs=[("韋馱", "wei tuo"), ("祈禱副群心", "qi dao fu qun xin")])

V("qielan_praise", "伽藍讚", "Praise of the Monastery Guardians (Sangharama)", ["伽藍讚", "伽藍主者"], [
  S("伽藍主者，合寺威靈，欽承佛敕共輸誠，", "Lords of the monastery, majestic spirits of the whole temple, reverently receive the Buddha's command and together offer their sincerity;"),
  S("擁護法王城，為翰為屏，梵剎永安寧。", "guarding the city of the Dharma King as its wall and screen, they keep the Buddha's temple forever in peace."),
  S("南無伽藍聖眾菩薩摩訶薩", "Homage to the holy assembly of Saṅghārāma guardians, bodhisattva-mahāsattvas.", "Chanted three times. Yunqi's text has 南無護法藏菩薩.", repeat=3),
 ], LIT + ". Text as in CBETA J32nB277 雲棲法彙, whose closing name is 南無護法藏菩薩; modern books commonly use 南無伽藍聖眾菩薩摩訶薩. Used in the evening service.",
 category="verse", pairs=[("伽藍", "qie lan"), ("為翰為屏", "wei han wei ping"), ("梵剎", "fan cha")])
