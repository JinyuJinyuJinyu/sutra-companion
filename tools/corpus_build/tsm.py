from lib import emit, S
from readings import derive

# Each mantra: (title zh, title en, [ (zh segment, chanting pinyin, IAST, gloss), ... ])
M = [
 ("如意寶輪王陀羅尼", "Wish-Fulfilling Jewel Wheel King Dhāraṇī (Cintāmaṇicakra)", [
  ("南無佛馱耶．南無達摩耶．南無僧伽耶．", "na mo fo tuo ye na mo da mo ye na mo seng qie ye", "namo buddhāya namo dharmāya namaḥ saṅghāya", "Homage to the Buddha, the Dharma, and the Sangha."),
  ("南無觀自在菩薩摩訶薩．具大悲心者．", "na mo guan zi zai pu sa mo he sa ju da bei xin zhe", "nama āryāvalokiteśvarāya bodhisattvāya mahāsattvāya mahākāruṇikāya", "Homage to Avalokiteśvara Bodhisattva Mahāsattva, the one of great compassion. (具大悲心者 is Chinese: 'one endowed with the mind of great compassion'.)"),
  ("怛姪他．唵．斫羯囉伐底．震多末尼．摩訶．缽蹬謎．", "da zhi tuo an zhuo jie la fa di zhen duo mo ni mo he bo deng mi", "tadyathā oṃ cakravarti cintāmaṇi mahāpadme", "Thus: Oṃ, wheel-turning wish-fulfilling jewel, great lotus!"),
  ("嚕嚕嚕嚕．底瑟吒．爍囉阿羯利．沙夜吽．癹莎訶．", "lu lu lu lu di se zha shuo la a jie li sha ye hong ba suo he", "ru ru ru ru tiṣṭha jvala ākarṣāya hūṃ phaṭ svāhā", "Interpretive: 'Ru ru ru ru! Stand firm! Blazing one, draw (us) near! Hūṃ phaṭ svāhā.'"),
  ("唵．缽蹋摩．震多末尼．爍囉吽．", "an bo ta mo zhen duo mo ni shuo la hong", "oṃ padma cintāmaṇi jvala hūṃ", "Heart mantra: 'Oṃ, lotus wish-fulfilling jewel, blaze! Hūṃ.'"),
  ("唵．跋喇陀．缽亶謎吽。", "an ba la tuo bo dan mi hong", "oṃ varada padme hūṃ", "Secondary heart mantra: 'Oṃ, giver of boons, O lotus, hūṃ!'"),
 ]),
 ("消災吉祥神咒", "Auspicious Spirit Mantra for Averting Disasters", [
  ("曩謨三滿哆．母馱喃．阿缽囉底．賀多舍．娑曩喃．", "nang mo san man duo mu tuo nan a bo la di he duo she suo nang nan", "namaḥ samanta-buddhānām apratihata-śāsanānām", "Homage to all the Buddhas, whose teaching is unobstructed."),
  ("怛姪他．唵．佉佉．佉呬．佉呬．吽吽．", "da zhi tuo an qie qie qie xi qie xi hong hong", "tadyathā oṃ kha kha khāhi khāhi hūṃ hūṃ", "Interpretive: 'Thus: Oṃ! Kha kha! Devour, devour (calamity)! Hūṃ hūṃ!'"),
  ("入嚩囉．入嚩囉．缽囉入嚩囉．缽囉入嚩囉．", "ru wa la ru wa la bo la ru wa la bo la ru wa la", "jvala jvala prajvala prajvala", "'Blaze, blaze! Blaze forth, blaze forth!'"),
  ("底瑟奼．底瑟奼．瑟致哩．瑟致哩．娑癹吒．娑癹吒．", "di se zha di se zha se zhi li se zhi li suo ba zha suo ba zha", "tiṣṭha tiṣṭha ṣṭiri ṣṭiri sphaṭ sphaṭ", "Interpretive: 'Stand firm, stand firm! … Burst, burst (the obstacles)!'"),
  ("扇底迦．室哩曳．娑嚩訶。", "shan di jia shi li yi suo wa he", "śāntika śriye svāhā", "'For peace and good fortune, svāhā!'"),
 ]),
 ("功德寶山神咒", "Spirit Mantra of the Jewel Mountain of Merit", [
  ("南無佛馱耶．南無達摩耶．南無僧伽耶．", "na mo fo tuo ye na mo da mo ye na mo seng qie ye", "namo buddhāya namo dharmāya namaḥ saṅghāya", "Homage to the Buddha, the Dharma, and the Sangha."),
  ("唵．悉帝護嚕嚕．悉都嚕．", "an xi di hu lu lu xi du lu", "oṃ siddhi hulu hulu sidhulu", "Interpretive: 'Oṃ, accomplishment! Quickly, quickly…'"),
  ("只利波．吉利婆．悉達哩．布嚕哩．娑嚩訶。", "zhi li bo ji li po xi da li bu lu li suo wa he", "kṛpa kṛpa siddhāni pūrāṇi svāhā", "Interpretive: '…(by) compassion, may all accomplishments be fulfilled, svāhā!' Reconstruction uncertain."),
 ]),
 ("佛母準提神咒", "Cundī Mantra of the Buddha-Mother", [
  ("稽首皈依蘇悉帝．頭面頂禮七俱胝．", "qi shou gui yi su xi di tou mian ding li qi ju zhi", "I bow my head and take refuge in the Accomplished One (susiddhi); with my forehead at their feet I pay homage to the seven koṭis (of Buddhas).", "Introductory verse in Chinese (not a mantra); tr.en is a translation."),
  ("我今稱讚大準提．惟願慈悲垂加護．", "wo jin cheng zan da zhun ti wei yuan ci bei chui jia hu", "I now praise the great Cundī: in compassion, please bestow your protection.", "Introductory verse in Chinese; tr.en is a translation."),
  ("南無颯哆喃．三藐三菩陀．俱胝喃．", "na mo sa duo nan san miao san pu tuo ju zhi nan", "namaḥ saptānāṃ samyaksaṃbuddha-koṭīnāṃ", "Homage to the seven koṭis of perfectly awakened Buddhas."),
  ("怛姪他．唵．折戾主戾．準提娑婆訶。", "da zhi tuo an zhe li zhu li zhun ti suo po he", "tadyathā oṃ cale cule cundi svāhā", "Thus: 'Oṃ cale cule cundī svāhā' (invocation of Cundī; the syllables are not glossed in the tradition)."),
 ]),
 ("聖無量壽決定光明王陀羅尼", "Dhāraṇī of the Holy King of Measureless Life and Determined Radiance (Aparimitāyus)", [
  ("唵．捺摩巴葛瓦帝．阿巴囉密沓．阿優哩阿納．", "an na mo ba ge wa di a ba la mi da a you li a na", "oṃ namo bhagavate aparimitāyur-jñāna-", "Oṃ, homage to the Blessed One of measureless life and wisdom,"),
  ("蘇必你．實執沓．牒左囉宰也．怛塔哿達也．", "su bi ni shi zhi da die zuo la zai ye da ta ge da ye", "-suviniścita-tejo-rājāya tathāgatāya", "the king of well-determined radiance, the Tathāgata,"),
  ("阿囉訶帝．三藥三不達也．怛你也塔．", "a la he di san yao san bu da ye da ni ye ta", "arhate samyaksaṃbuddhāya tadyathā", "the arhat, the perfectly awakened one. Thus:"),
  ("唵．薩哩巴．桑斯葛哩．叭哩述沓．達囉馬帝．", "an sa li ba sang si ge li ba li shu da da la ma di", "oṃ sarva-saṃskāra-pariśuddha-dharmate", "Oṃ, you whose nature is purified of all conditioned things,"),
  ("哿哿捺．桑馬兀哿帝．莎巴瓦．比述帝．", "ge ge na sang ma wu ge di suo ba wa bi shu di", "gagana-samudgate svabhāva-viśuddhe", "risen up like space, pure in your own nature,"),
  ("馬喝捺也．叭哩瓦哩娑訶。", "ma he na ye ba li wa li suo he", "mahānaya-parivāre svāhā", "Interpretive: 'with a great retinue (of the Great Vehicle), svāhā!'"),
 ]),
 ("藥師灌頂真言", "Medicine Buddha Consecration Mantra (Bhaiṣajyaguru)", [
  ("南無薄伽伐帝．鞞殺社．窶嚕薜琉璃．缽喇婆．喝囉闍也．", "na mo bo qie fa di pi sha she ju lu bi liu li bo la po he la she ye", "namo bhagavate bhaiṣajya-guru-vaiḍūrya-prabha-rājāya", "Homage to the Blessed One, the Medicine Master, King of Lapis Lazuli Light,"),
  ("怛他揭多也．阿囉喝帝．三藐三勃陀耶．", "da tuo jie duo ye a la he di san miao san bo tuo ye", "tathāgatāya arhate samyaksaṃbuddhāya", "the Tathāgata, the arhat, the perfectly awakened one."),
  ("怛姪他．唵．鞞殺逝．鞞殺逝．鞞殺社．三沒揭帝莎訶。", "da zhi tuo an pi sha shi pi sha shi pi sha she san mo jie di suo he", "tadyathā oṃ bhaiṣajye bhaiṣajye bhaiṣajya-samudgate svāhā", "Thus: 'Oṃ, healer, healer, you who arose as the healer, svāhā!'"),
 ]),
 ("觀音靈感真言", "Guanyin Spiritual Response Mantra", [
  ("唵．嘛呢叭彌吽．", "an ma ni ba mi hong", "oṃ maṇi padme hūṃ", "The six-syllable mantra of Avalokiteśvara; often glossed 'Oṃ, the jewel in the lotus, hūṃ' (interpretive)."),
  ("麻曷倪牙納．積都特巴達．積特些納．", "ma he ni ya na ji du te ba da ji te xie na", "mahājñāna-cittotpāda cittasya na", "Interpretive: 'arising of the mind of great wisdom; of that mind (there is) no…'"),
  ("微達哩葛．薩而斡而塔．卜哩悉塔葛．", "wei da li ge sa er wo er ta bu li xi ta ge", "vitarka sarvārtha bhūri siddhaka", "Interpretive: '…discursive thought; accomplishing all aims in abundance,'"),
  ("納補囉納．納卜哩．丟忒班納．捺麻嚧吉．說囉耶莎訶。", "na bu la na na bu li diu te ban na na ma lu ji shuo la ye suo he", "na pūraṇa na bhūri nityodbhava namo lokeśvarāya svāhā", "Interpretive: '…ever-arising; homage to the Lord of the World, svāhā!' Reconstruction uncertain."),
 ]),
 ("七佛滅罪真言", "Mantra of the Seven Buddhas for Eradicating Offenses", [
  ("離婆離婆帝．求訶求訶帝．陀羅尼帝．尼訶囉帝．", "li po li po di qiu he qiu he di tuo luo ni di ni he la di", "repa repate kuha kuhate dharaṇite nirhārate", "Uncertain reconstruction. The mantra is chanted for purification of past wrongdoing."),
  ("毗黎你帝．摩訶伽帝．真陵乾帝．莎婆訶。", "pi li ni di mo he qie di zhen ling qian di suo po he", "vimalite mahāgate jvalaṃkate svāhā", "Uncertain reconstruction; possibly '(O) stainless one, great one, blazing one, svāhā!'"),
 ]),
 ("往生淨土神咒", "Pure Land Rebirth Mantra", [
  ("南無阿彌多婆夜．哆他伽多夜．哆地夜他．", "na mo a mi duo po ye duo ta qie duo ye duo di ye ta", "namo amitābhāya tathāgatāya tadyathā", "Homage to Amitābha, the Tathāgata. Thus:"),
  ("阿彌利都婆毗．阿彌利哆．悉耽婆毗．", "a mi li du po pi a mi li duo xi dan po pi", "amṛtodbhave amṛta-siddhaṃbhave", "Interpretive: 'O source of the deathless, O you born of perfected ambrosia,'"),
  ("阿彌唎哆．毗迦蘭帝．阿彌唎哆．毗迦蘭多．", "a mi li duo pi jia lan di a mi li duo pi jia lan duo", "amṛta-vikrānte amṛta-vikrānta-", "Interpretive: 'O deathless stride, deathless stride…'"),
  ("伽彌膩．伽伽那．枳多迦利．娑婆訶。", "qie mi ni qie qie na zhi duo jia li suo po he", "-gāmine gagana-kīrti-kare svāhā", "Interpretive: '…going through the sky, spreading glory, svāhā!' (Same text as rebirth_mantra.json.)"),
 ]),
 ("大吉祥天女咒", "Great Auspicious Goddess Mantra (Śrī Mahādevī; 善天女咒)", [
  ("南無佛陀．南無達摩．南無僧伽．南無室利．摩訶提鼻耶．", "na mo fo tuo na mo da mo na mo seng qie na mo shi li mo he ti bi ye", "namo buddhāya namo dharmāya namaḥ saṅghāya namaḥ śrī-mahādevīye", "Homage to the Buddha, the Dharma, and the Sangha; homage to Śrī Mahādevī, the great goddess of good fortune."),
  ("怛你也他．波利富樓那．遮利三曼陀．達舍尼．", "da ni ye ta bo li fu lou na zhe li san man tuo da she ni", "tadyathā paripūrṇa-cāre samanta-darśane", "Thus: O you whose conduct is perfectly fulfilled, who see in all directions,"),
  ("摩訶毗訶羅伽帝．三曼陀．毗尼伽帝．", "mo he pi he luo qie di san man tuo pi ni qie di", "mahāvihāra-gate samanta-vidhamane", "Interpretive: 'dwelling in the great abode, dispelling (misfortune) everywhere,'"),
  ("摩訶迦利野．波禰．波囉．波禰．", "mo he jia li ye bo mi bo la bo mi", "mahākārya pratiṣṭhāpane", "Interpretive: 'establishing the great work,'"),
  ("薩利嚩栗他．三曼陀．修缽黎帝．", "sa li wa li ta san man tuo xiu bo li di", "sarvārtha samanta supratipūrṇe", "Interpretive: 'fulfilling all aims, completely and in every way,'"),
  ("富隸那．阿利那．達摩帝．", "fu li na a li na da mo di", "pūrṇe āyana-dharmatā", "Interpretive: 'full, (by) the nature of the Dharma that comes,'"),
  ("摩訶毗鼓畢帝．摩訶彌勒帝．", "mo he pi gu bi di mo he mi le di", "mahāvikurvite mahāmaitrī", "Interpretive: 'of great transformative power, of great loving-kindness,'"),
  ("婁簸僧祇帝．醯帝簁．僧祇醯帝．", "lou bo seng qi di xi di shai seng qi xi di", "upasaṃhite hitaiṣi saṃgṛhīte", "Interpretive: 'endowed (with it), seeking (our) welfare, embracing (all),'"),
  ("三曼陀．阿他阿㝹．婆羅尼。", "san man tuo a ta a nou po luo ni", "samantārtha-anupālane", "Interpretive: 'protecting the welfare of all.' Some books add 娑婆訶 (svāhā) at the end."),
 ]),
]

segs, pairs = [], []
for k, (tzh, ten, lines) in enumerate(M, 1):
    for j, (zh, py, iast, gloss) in enumerate(lines):
        note = (f"Mantra {k} of 10: {tzh} ({ten}). " if j == 0 else "") + gloss
        segs.append(S(zh, iast, note))
        pairs.append((zh, py))

emit("ten_small_mantras", {"zh": "十小咒", "en": "The Ten Short Mantras"},
     ["十小咒", "Ten Small Mantras"], "mantra",
     {"canon": "various (T0956/T1080 如意輪, T0963 消災, T1077 準提, T0937 無量壽, T0449 藥師, T1484, T0368 往生, T0665 金光明 吉祥天女 …)",
      "text_basis": "Modern liturgical text of the morning-service 十小咒 (禪門日誦 / 佛門必備課誦本). Compared with CBETA J19nB044 諸經日誦集要 (Ming), the earliest attested grouping, and with the Chinese text in English Wikipedia's 'Ten Small Mantras' article. Choices: modern 佛馱耶/斫羯囉/爍囉阿羯利/唵跋喇陀/缽亶謎吽 (Ming 佛陀耶/斫揭囉/爍囉阿揭利/唵缽刺陀/缽亶迷吽); 颯哆喃/折戾主戾 (Ming 薩哆喃/折隸主隸); 聖無量壽 uses the CBETA/Ming spelling 密沓/實執沓/牒左/怛塔/怛你也塔/述沓 (some modern books print 打/爹/他, which are read the same way in chanting), with ending 叭哩瓦哩娑訶 (Ming 莎喝); 觀音靈感真言 (Ming title 觀音感應真言) uses 叭彌, 丟忒, 捺麻 (Ming 叭𡄣, 哪麻); 七佛滅罪 陀羅尼帝, 真陵乾帝; 吉祥天女 阿利那 (Ming 阿夜那). The 往生咒 (#9) is the same text as rebirth_mantra.json. The titles are not included as chanted segments: each mantra's first segment names it in note.en. Phrases follow the 課誦本's ． punctuation, grouped into display-sized segments."},
     {"en": {"translator": "AI draft (Claude) for sutra-companion: Sanskrit (IAST) restorations following commonly circulated reconstructions; glosses are interpretive and several restorations (功德寶山, 觀音靈感, 七佛滅罪, 吉祥天女) are uncertain; unreviewed. The two Chinese verse lines of the 準提 preface are translated rather than restored.",
             "source": "original draft for sutra-companion; tr.en is a phonetic Sanskrit restoration (not a translation), except where noted; note.en is an interpretive gloss",
             "license": "draft", "status": "draft"}},
     segs, readings=derive(pairs))
