"""Diamond Sutra (T0235, Kumārajīva), modern liturgical text, with William Gemmell's 1912 English (PD).

Data format below: blocks separated by blank lines. A block is
    zh line
    en line
    [NOTE: optional note]
A line "§N" before a block starts section N (its heading goes into that segment's note).
"""
import re
from lib import emit, S
from readings import derive

SECTIONS = {
 1: ("法會因由分第一", "The Assembly"),
 2: ("善現啟請分第二", "Subhuti's Request"),
 3: ("大乘正宗分第三", "The True Teaching of the Great Vehicle"),
 4: ("妙行無住分第四", "Wondrous Practice without Abiding"),
 5: ("如理實見分第五", "Seeing Truly, in Accord with Principle"),
 6: ("正信希有分第六", "True Faith Is Rare"),
 7: ("無得無說分第七", "Nothing Attained, Nothing Taught"),
 8: ("依法出生分第八", "Born of the Dharma"),
 9: ("一相無相分第九", "The One Mark Is No Mark"),
 10: ("莊嚴淨土分第十", "Adorning the Pure Land"),
 11: ("無為福勝分第十一", "The Superior Merit of the Unconditioned"),
 12: ("尊重正教分第十二", "Honouring the True Teaching"),
 13: ("如法受持分第十三", "Receiving and Keeping It as Taught"),
 14: ("離相寂滅分第十四", "Beyond Marks, Tranquil and Extinct"),
 15: ("持經功德分第十五", "The Merit of Keeping This Sutra"),
 16: ("能淨業障分第十六", "Purifying Karmic Obstructions"),
 17: ("究竟無我分第十七", "Ultimately There Is No Self"),
 18: ("一體同觀分第十八", "One Body, Seeing All Alike"),
 19: ("法界通化分第十九", "Transforming the Whole Dharma Realm"),
 20: ("離色離相分第二十", "Beyond Form and Marks"),
 21: ("非說所說分第二十一", "Teaching with Nothing Taught"),
 22: ("無法可得分第二十二", "No Dharma to Be Attained"),
 23: ("淨心行善分第二十三", "A Pure Mind Practising Goodness"),
 24: ("福智無比分第二十四", "Merit and Wisdom beyond Compare"),
 25: ("化無所化分第二十五", "Transforming with No One Transformed"),
 26: ("法身非相分第二十六", "The Dharma Body Is Not Marks"),
 27: ("無斷無滅分第二十七", "Neither Cut Off nor Annihilated"),
 28: ("不受不貪分第二十八", "Neither Receiving nor Craving"),
 29: ("威儀寂靜分第二十九", "Tranquil Deportment"),
 30: ("一合理相分第三十", "The Principle of the Composite Whole"),
 31: ("知見不生分第三十一", "Views Not Arising"),
 32: ("應化非真分第三十二", "Manifestations Are Not the Real"),
}

DATA = r'''
金剛般若波羅蜜經
The Diamond Sutra (Chin-Kang-Ching) or Prajna-Paramita
NOTE: Title, chanted at the start.

§1
如是我聞：一時，佛在舍衛國祇樹給孤獨園，
Thus have I heard concerning our Lord Buddha:— Upon a memorable occasion, the Lord Buddha sojourned in the kingdom of Shravasti, lodging in the grove of Jeta, a park within the imperial domain, which Jeta, the heir-apparent, bestowed upon Sutana, a benevolent Minister of State, renowned for his charities and benefactions.

與大比丘眾千二百五十人俱。
With the Lord Buddha, there were assembled together twelve hundred and fifty mendicant disciples, all of whom had attained to eminent degrees of spiritual wisdom.

爾時，世尊食時，著衣持缽，入舍衛大城乞食。
As it approached the hour for the morning meal, Lord Buddha, Honoured of the Worlds, attired himself in a mendicant's robe, and bearing an alms-bowl in his hands, walked towards the great city of Shravasti, which he entered to beg for food.

於其城中，次第乞已，還至本處。
Within the city he proceeded from door to door, and received such donations as the good people severally bestowed. Concluding this religious exercise, the Lord Buddha returned to the grove of Jeta,

飯食訖，收衣缽，洗足已，敷座而坐。
and partook of the frugal meal received as alms. Thereafter he divested himself of his mendicant's robe, laid aside the venerated alms-bowl, bathed his sacred feet, and accepted the honoured seat reserved for him by his disciples.

§2
時，長老須菩提在大眾中，即從座起，偏袒右肩，右膝著地，合掌恭敬，而白佛言：
Upon that occasion, the venerable Subhuti occupied a place in the midst of the assembly. Rising from his seat, with cloak arranged in such manner that his right shoulder was disclosed, Subhuti knelt upon his right knee, then pressing together the palms of his hands, he respectfully raised them towards Lord Buddha, saying:

希有，世尊！如來善護念諸菩薩，善付囑諸菩薩。
"Thou art of transcendent wisdom, Honoured of the Worlds! With wonderful solicitude, Thou dost preserve in the faith, and instruct in the Law, this illustrious assembly of enlightened disciples.

世尊！善男子、善女人，發阿耨多羅三藐三菩提心，云何應住？云何降伏其心？
Honoured of the Worlds! if a good disciple, whether man or woman, seeks to obtain supreme spiritual wisdom, what immutable Law shall sustain the mind of that disciple, and bring into subjection every inordinate desire?"

佛言：善哉，善哉！須菩提！如汝所說，如來善護念諸菩薩，善付囑諸菩薩。
The Lord Buddha replied to Subhuti, saying: "Truly a most excellent theme! As you affirmed, I preserve in the faith, and instruct in the Law, this illustrious assembly of enlightened disciples.

汝今諦聽，當為汝說：善男子、善女人，發阿耨多羅三藐三菩提心，應如是住，如是降伏其心。
Attend diligently unto me, and I shall enunciate a Law whereby the mind of a good disciple, whether man or woman, seeking to obtain supreme spiritual wisdom, shall be adequately sustained, and enabled to bring into subjection every inordinate desire."

唯然，世尊！願樂欲聞。
Subhuti was gratified, and signified glad consent.

§3
佛告須菩提：諸菩薩摩訶薩，應如是降伏其心：
Thereupon, the Lord Buddha, with majesty of person, and perfect articulation, proceeded to deliver the text of this Scripture, saying:— "By this wisdom shall enlightened disciples be enabled to bring into subjection every inordinate desire!

所有一切眾生之類：若卵生、若胎生、若濕生、若化生；若有色、若無色；若有想、若無想；若非有想非無想，
Every species of life, whether hatched in the egg, formed in the womb, evolved from spawn, produced by metamorphosis, with or without form or intelligence, possessing or devoid of natural instinct —

我皆令入無餘涅槃而滅度之。
from these changeful conditions of being, I command you to seek deliverance, in the transcendental concept of Nirvana.

如是滅度無量、無數、無邊眾生，實無眾生得滅度者。
Thus, you shall be delivered from an immeasurable, innumerable, and illimitable world of sentient life; but, in reality, there is no world of sentient life from which to seek deliverance.

何以故？須菩提！若菩薩有我相、人相、眾生相、壽者相，即非菩薩。
And why? Because, in the minds of enlightened disciples there have ceased to exist such arbitrary concepts of phenomena as an entity, a being, a living being, or a personality.

§4
復次，須菩提！菩薩於法，應無所住，行於布施，所謂不住色布施，不住聲、香、味、觸、法布施。
"Moreover, Subhuti, an enlightened disciple ought to act spontaneously in the exercise of charity, uninfluenced by sensuous phenomena such as sound, odour, taste, touch, or Law.

須菩提！菩薩應如是布施，不住於相。
Subhuti, it is imperative that an enlightened disciple, in the exercise of charity, should act independently of phenomena.

何以故？若菩薩不住相布施，其福德不可思量。
And why? Because, acting without regard to illusive forms of phenomena, he will realise in the exercise of charity, a merit inestimable and immeasurable.

須菩提！於意云何？東方虛空可思量不？不也，世尊！須菩提！南、西、北方、四維、上、下虛空，可思量不？不也，世尊！
"Subhuti, what think you? Is it possible to estimate the distance comprising the illimitable universe of space?" Subhuti replied, saying: "Honoured of the Worlds! It is impossible to estimate the distance comprising the illimitable universe of space."
NOTE: Gemmell renders the two questions (the east; the south, west, north, intermediate points, zenith and nadir) as one, so they share one segment.

須菩提！菩薩無住相布施，福德亦復如是不可思量。
The Lord Buddha thereupon discoursed, saying: "It is equally impossible to estimate the merit of an enlightened disciple, who discharges the exercise of charity, unperturbed by the seductive influences of phenomena.

須菩提！菩薩但應如所教住。
Subhuti, the mind of an enlightened disciple ought thus to be indoctrinated."

§5
須菩提！於意云何？可以身相見如來不？
The Lord Buddha interrogated Subhuti, saying: "What think you? Is it possible that by means of his physical body, the Lord Buddha may be clearly perceived?"

不也，世尊！不可以身相得見如來。
Subhuti replied, saying: "No! Honoured of the Worlds! It is impossible that by means of his physical body, the Lord Buddha may be clearly perceived.

何以故？如來所說身相，即非身相。
And why? Because, what the Lord Buddha referred to as a physical body, is in reality not merely a physical body."

佛告須菩提：凡所有相，皆是虛妄。若見諸相非相，即見如來。
Thereupon the Lord Buddha addressed Subhuti, saying: "Every form or quality of phenomena is transient and illusive. When the mind realises that the phenomena of life are not real phenomena, the Lord Buddha may then be clearly perceived."

§6
須菩提白佛言：世尊！頗有眾生，得聞如是言說章句，生實信不？
Subhuti enquired of the Lord Buddha, saying: "Honoured of the Worlds! In future ages, when this scripture is proclaimed, amongst those beings destined to hear, shall any conceive within their minds a sincere, unmingled faith?"

佛告須菩提：莫作是說！如來滅後，後五百歲，有持戒修福者，
The Lord Buddha replied to Subhuti, saying: "Have no such apprehensive thought! Even at the remote period of five centuries subsequent to the Nirvana of the Lord Buddha, there will be many disciples observing the monastic vows, and assiduously devoted to good works.

於此章句，能生信心，以此為實。
These, hearing this scripture proclaimed, will believe in its immutability, and similarly conceive within their minds a pure, unmingled faith.

當知是人，不於一佛、二佛、三四五佛而種善根，已於無量千萬佛所種諸善根。
Besides, it is important to realise that faith thus conceived, is not exclusively in virtue of the insular thought of any particular Buddha, but because of its affiliation with the concrete thoughts of myriad Buddhas, throughout infinite ages.

聞是章句，乃至一念生淨信者，
Therefore, amongst the beings destined to hear this Scripture proclaimed, many, by momentary reflection, will intuitively conceive a pure and holy faith.

須菩提！如來悉知悉見，是諸眾生得如是無量福德。
"Subhuti, the Lord Buddha by his prescience, is perfectly cognisant of all such potential disciples, and for these also there is reserved an immeasurable merit.

何以故？是諸眾生，無復我相、人相、眾生相、壽者相，無法相，亦無非法相。
And why? Because, the minds of these disciples will not revert to such arbitrary concepts of phenomena as an entity, a being, a living being, a personality, qualities or ideas coincident with Law, or existing apart from the idea of Law.

何以故？是諸眾生，若心取相，即為著我、人、眾生、壽者；
And why? Because, assuming the permanency and reality of phenomena, the minds of these disciples would be involved in such distinctive ideas as an entity, a being, a living being, and a personality.

若取法相，即著我、人、眾生、壽者。
Affirming the permanency and reality of qualities or ideas coincident with Law, their minds would inevitably be involved in resolving these same definitions.

何以故？若取非法相，即著我、人、眾生、壽者。
Postulating the inviolate nature of qualities or ideas which have an existence apart from the Law, there yet remain to be explained these abstruse distinctions — an entity, a being, a living being, and a personality.

是故不應取法，不應取非法。
Therefore, enlightened disciples ought not to affirm the permanency or reality of qualities or ideas coincident with Law, nor postulate as being of an inviolate nature, qualities or ideas having an existence apart from the concept of Law.

以是義故，如來常說：汝等比丘，知我說法，如筏喻者；
"Thus, we are enabled to appreciate the significance of those words which the Lord Buddha invariably repeated to his followers: 'You disciples must realise that the Law which I enunciated, was presented before your minds in the simile of a raft.

法尚應捨，何況非法？
If the Law — having fulfilled its function in bearing you to the other shore (Nirvana) — with its coincident qualities and ideas must inevitably be abandoned, how much more inevitable must be the abandonment of qualities or ideas which have an existence apart from the Law?'"

§7
須菩提！於意云何？如來得阿耨多羅三藐三菩提耶？如來有所說法耶？
The Lord Buddha addressed Subhuti, saying: "What think you? Has the Lord Buddha really attained to supreme spiritual wisdom? Or has he a system of doctrine which can be specifically formulated?"

須菩提言：如我解佛所說義，無有定法，名阿耨多羅三藐三菩提，亦無有定法，如來可說。
Subhuti replied, saying: "As I understand the meaning of the Lord Buddha's discourse, he has no system of doctrine which can be specifically formulated; nor can the Lord Buddha express, in explicit terms, a form of knowledge which can be described as supreme spiritual wisdom.

何以故？如來所說法，皆不可取、不可說，非法、非非法。
And why? Because, what the Lord Buddha adumbrated in terms of the Law, is transcendental and inexpressible. Being a purely spiritual concept, it is neither consonant with Law, nor synonymous with anything apart from the Law.

所以者何？一切賢聖，皆以無為法而有差別。
Thus is exemplified the manner by which wise disciples and holy Buddhas, regarding intuition as the Law of their minds, severally attained to different planes of spiritual wisdom."

§8
須菩提！於意云何？若人滿三千大千世界七寶，以用布施，是人所得福德，寧為多不？
The Lord Buddha addressed Subhuti, saying: "What think you? If a benevolent person bestowed as alms, an abundance of the seven treasures sufficient to fill the universe, would there accrue to that person a considerable merit?"

須菩提言：甚多，世尊！何以故？是福德，即非福德性，是故如來說福德多。
Subhuti replied, saying: "A very considerable merit, Honoured of the Worlds! And why? Because, what is referred to does not partake of the nature of ordinary merit, and in this sense the Lord Buddha made mention of a 'considerable' merit."

若復有人，於此經中受持，乃至四句偈等，為他人說，其福勝彼。
The Lord Buddha rejoined, saying: "If a disciple adhered with implicit faith to a stanza of this Scripture, and diligently explained it to others, the intrinsic merit of that disciple would be relatively greater.

何以故？須菩提！一切諸佛，及諸佛阿耨多羅三藐三菩提法，皆從此經出。
And why? Because, Subhuti, the holy Buddhas, and the Law by which they attained to supreme spiritual wisdom, severally owe their inception to the truth of this sacred Scripture.

須菩提！所謂佛法者，即非佛法。
Subhuti, what is ordinarily termed the Buddhic Law, is not really a Law attributive to Buddha."

§9
須菩提！於意云何？須陀洹能作是念：我得須陀洹果不？
The Lord Buddha enquired of Subhuti, saying: "What think you? May a Scrotapatti (having entered the stream which bears on to Nirvana) thus moralise within himself, 'I have obtained the fruits commensurate with the merit of a Scrotapatti'?"

須菩提言：不也，世尊！何以故？須陀洹名為入流，而無所入，不入色、聲、香、味、觸、法，是名須陀洹。
Subhuti replied, saying: "No! Honoured of the Worlds! And why? Because, Scrotapatti is simply a descriptive term signifying 'having entered the stream.' A disciple who avoids the seductive phenomena of form, sound, odour, taste, touch, and Law, is named a Scrotapatti."

須菩提！於意云何？斯陀含能作是念：我得斯陀含果不？
The Lord Buddha again enquired of Subhuti, saying: "What think you? May a Sakridagami (who is subject only to one more reincarnation) thus muse within himself, 'I have obtained the fruits consonant with the merit of a Sakridagami'?"

須菩提言：不也，世尊！何以故？斯陀含名一往來，而實無往來，是名斯陀含。
Subhuti replied, saying: "No! Honoured of the Worlds! And why? Because, Sakridagami is merely a descriptive title denoting 'only one more reincarnation'; but in reality there is no such condition as 'only one more reincarnation,' hence Sakridagami is merely a descriptive title."

須菩提！於意云何？阿那含能作是念：我得阿那含果不？
The Lord Buddha once again enquired of Subhuti, saying: "What think you? May an Anagami (having entire immunity from reincarnation) thus reflect within himself, 'I have obtained the fruits which accord with the merit of an Anagami'?"

須菩提言：不也，世尊！何以故？阿那含名為不來，而實無不來，是故名阿那含。
Subhuti replied, saying: "No! Honoured of the Worlds! And why? Because, Anagami is merely a designation meaning 'immunity from reincarnation'; but in reality there is no such condition as 'immunity from reincarnation,' hence Anagami is merely a convenient designation."

須菩提！於意云何？阿羅漢能作是念：我得阿羅漢道不？
The Lord Buddha yet again enquired of Subhuti, saying: "What think you? May an Arhat (having attained to absolute quiescence of mind) thus meditate within himself, 'I have obtained the condition of an Arhat'?"

須菩提言：不也，世尊！何以故？實無有法名阿羅漢。
Subhuti replied, saying: "No! Honoured of the Worlds! And why? Because, there is not in reality a condition synonymous with the term Arhat.

世尊！若阿羅漢作是念：我得阿羅漢道，即為著我、人、眾生、壽者。
Honoured of the Worlds! if an Arhat thus meditates within himself, 'I have obtained the condition of an Arhat,' there would be obvious recurrence of such arbitrary concepts as an entity, a being, a living being, and a personality.

世尊！佛說我得無諍三昧，人中最為第一，是第一離欲阿羅漢。
Honoured of the Worlds! When the Lord Buddha declared that in absolute quiescence of mind, perfect observance of the Law, and true spiritual perception, I was pre-eminent amongst the disciples,

世尊！我不作是念：我是離欲阿羅漢。
I did not cogitate thus within myself, 'I am an Arhat, freed from desire!'

世尊！我若作是念：我得阿羅漢道，世尊則不說須菩提是樂阿蘭那行者；
Had I thus cogitated, 'I have obtained the condition of an Arhat,' the 'Honoured of the Worlds' would not have declared concerning me, 'Subhuti delights in the austerities practised by the Aranyaka';

以須菩提實無所行，而名須菩提是樂阿蘭那行。
but, in reality, Subhuti was perfectly quiescent and oblivious to phenomena; hence the allusion, 'Subhuti delights in the austerities practised by the Aranyaka.'"

§10
佛告須菩提：於意云何？如來昔在然燈佛所，於法有所得不？
The Lord Buddha addressed Subhuti, saying: "What think you? When the Lord Buddha, in a previous life, was a disciple of Dipankara Buddha, was there communicated to him any prescribed Law, or system of doctrine, whereby he eventually became a Buddha?"

不也，世尊！如來在然燈佛所，於法實無所得。
Subhuti replied, saying: "No! Honoured of the Worlds! When the Lord Buddha was a disciple of Dipankara Buddha, neither prescribed Law nor system of doctrine was communicated to him, whereby he eventually became a Buddha."

須菩提！於意云何？菩薩莊嚴佛土不？
The Lord Buddha addressed Subhuti, saying: "What think you? may an enlightened disciple thus ponder within himself, 'I shall create numerous Buddhist Kingdoms'?"

不也，世尊！何以故？莊嚴佛土者，即非莊嚴，是名莊嚴。
Subhuti replied, saying: "No! Honoured of the Worlds! And why? Because, kingdoms thus created would not in reality be Buddhist kingdoms, therefore 'the creation of numerous Buddhist kingdoms' is merely a figure of speech."

是故，須菩提！諸菩薩摩訶薩，應如是生清淨心，
The Lord Buddha, continuing, addressed Subhuti, saying: "Enlightened disciples ought therefore to engender within themselves a pure and holy mind;

不應住色生心，不應住聲、香、味、觸、法生心，應無所住而生其心。
they ought not to depend on the phenomena of form, sound, odour, taste, touch, or Law; they ought to sedulously cultivate a mind independent of every material aid."

須菩提！譬如有人，身如須彌山王，於意云何？是身為大不？
The Lord Buddha addressed Subhuti, saying: "Supposing a man with a body as pretentious as Sumeru, prince among mountains, would you esteem such a body as being great?"

須菩提言：甚大，世尊！何以故？佛說非身，是名大身。
Subhuti replied, saying: "Exceedingly great, Honoured of the Worlds! And why? Because, the Lord Buddha referred not to a physical body, but to mental and spiritual concepts of bodies, in which sense a body may be regarded as really Great.

§11
須菩提！如恆河中所有沙數，如是沙等恆河，於意云何？是諸恆河沙，寧為多不？
The Lord Buddha addressed Subhuti, saying: "If there were rivers Ganges as numerous as the sands of the Ganges, would the aggregate grains of sand be of considerable number?"

須菩提言：甚多，世尊！但諸恆河，尚多無數，何況其沙？
Subhuti replied, saying: "Of very considerable number, Honoured of the Worlds! The rivers Ganges alone would be innumerable, and much more innumerable would be the grains of sand."

須菩提！我今實言告汝：若有善男子、善女人，以七寶滿爾所恆河沙數三千大千世界，以用布施，得福多不？
The Lord Buddha thereupon addressed Subhuti, saying: "I have a truth to declare unto you! If a good disciple, whether man or woman, were to bestow in the exercise of charity, an abundance of the seven treasures, sufficient to fill as many boundless universes as there would be grains of sand in these innumerable rivers, would the cumulative merit of such a disciple be considerable?"

須菩提言：甚多，世尊！
Subhuti replied, saying: "Very considerable, Honoured of the Worlds!"

佛告須菩提：若善男子、善女人，於此經中，乃至受持四句偈等，為他人說，而此福德勝前福德。
The Lord Buddha then declared unto Subhuti, "If a good disciple, whether man or woman, were with implicit faith to adhere to a stanza of this Scripture, and diligently explain it to others, the consequent merit would be relatively greater than the other."

§12
復次，須菩提！隨說是經，乃至四句偈等，當知此處，一切世間天、人、阿修羅，皆應供養，如佛塔廟。
The Lord Buddha, continuing, said unto Subhuti: "Wherever this Scripture is proclaimed, even though it were but a stanza comprising four lines, you should realise that that place would be sanctified by the presence of the whole realm of gods, men, and terrestrial spirits, who ought unitedly to worship, as if before a sacred shrine of Buddha.

何況有人盡能受持讀誦？
But what encomium shall express the merit of a disciple who rigorously observes, and diligently studies, the text of this Scripture?

須菩提！當知是人成就最上第一希有之法。
Subhuti, you should realise that such a disciple will be endowed with spiritual powers commensurate with initiation in the supreme, incomparable, and most wonderful Law.

若是經典所在之處，即為有佛，若尊重弟子。
Whatever place constitutes a repository for this sacred Scripture, there also the Lord Buddha may be found, together with disciples worthy of reverence and honour."

§13
爾時，須菩提白佛言：世尊！當何名此經？我等云何奉持？
Upon that occasion, Subhuti enquired of the Lord Buddha, saying: "Honoured of the Worlds! by what name shall this Scripture be known, that we may regard it with reverence?"

佛告須菩提：是經名為金剛般若波羅蜜，以是名字，汝當奉持。
The Lord Buddha replied, saying: "Subhuti, this Scripture shall be known as The Diamond Sutra, 'The Transcendent Wisdom,' by means of which we reach 'The Other Shore.' By this name you shall reverently regard it!

所以者何？須菩提！佛說般若波羅蜜，即非般若波羅蜜，是名般若波羅蜜。
And why? Subhuti, what the Lord Buddha declared as 'transcendent wisdom' by means of which we reach 'the other shore,' is not essentially 'transcendent wisdom' — in its essence it transcends all wisdom."

須菩提！於意云何？如來有所說法不？
The Lord Buddha addressed Subhuti, saying: "What think you? Did the Lord Buddha formulate a precise system of Law or doctrine?"

須菩提白佛言：世尊！如來無所說。
Subhuti replied, saying: "Honoured of the Worlds! The Lord Buddha did not formulate a precise system of Law or doctrine."

須菩提！於意云何？三千大千世界所有微塵，是為多不？
The Lord Buddha addressed Subhuti, saying: "What think you? within the myriad worlds which comprise this universe, are the atoms of dust numerous?"

須菩提言：甚多，世尊！
Subhuti replied, saying: "Very numerous, Honoured of the Worlds!"

須菩提！諸微塵，如來說非微塵，是名微塵。
The Lord Buddha continuing his discourse, said: "Subhuti, the Lord Buddha declares that all these 'atoms of dust' are not essentially 'atoms of dust,' they are merely termed 'atoms of dust.'

如來說世界，非世界，是名世界。
The Lord Buddha also declares that those 'myriad worlds' are not really 'myriad worlds,' they are merely designated 'myriad worlds.'"

須菩提！於意云何？可以三十二相見如來不？
The Lord Buddha addressed Subhuti, saying: "What think you? Can the Lord Buddha be perceived by means of his thirty-two bodily distinctions?"

不也，世尊！不可以三十二相得見如來。
Subhuti replied, saying: "No! Honoured of the Worlds! the Lord Buddha cannot be perceived by means of his thirty-two bodily distinctions.

何以故？如來說三十二相，即是非相，是名三十二相。
And why? Because, what the Lord Buddha referred to as his 'thirty-two bodily distinctions,' are not in reality 'bodily distinctions,' they are merely defined as 'bodily distinctions.'"

須菩提！若有善男子、善女人，以恆河沙等身命布施；
The Lord Buddha addressed Subhuti, saying: "If a good disciple, whether man or woman, day by day sacrificed lives innumerable as the sands of the Ganges;

若復有人，於此經中，乃至受持四句偈等，為他人說，其福甚多。
and if another disciple adhered with implicit faith to a stanza of this Scripture, and diligently explained it to others, the intrinsic merit of such a disciple would be relatively greater than the other."

§14
爾時，須菩提聞說是經，深解義趣，涕淚悲泣，而白佛言：
Upon that occasion, the venerable Subhuti, hearing the text of this scripture proclaimed, and profoundly realising its meaning, was moved to tears. Addressing the Lord Buddha, he said:

希有，世尊！佛說如是甚深經典，我從昔來所得慧眼，未曾得聞如是之經。
"Thou art of transcendent wisdom, Honoured of the Worlds! The Lord Buddha in expounding this supreme canon of Scripture, surpassed in perspicuity every exposition previously heard by me, since my eyes were privileged to perceive this most excellent wisdom.

世尊！若復有人得聞是經，信心清淨，即生實相，當知是人，成就第一希有功德。
Honoured of the Worlds! in years to come, if disciples hearing this scripture proclaimed, and having within their minds a pure and holy faith, engender true concepts of the ephemeral nature of phenomena — we ought to realise that the cumulative merit of such disciples will be intrinsic and wonderful.

世尊！是實相者，則是非相，是故如來說名實相。
Honoured of the Worlds! The true concept of phenomena is, that these are not essentially phenomena, and hence the Lord Buddha declared that they are merely termed phenomena."

世尊！我今得聞如是經典，信解受持，不足為難。
"Honoured of the Worlds! having heard this unprecedented Scripture, faith, clear understanding, and firm resolve to observe its precepts, follow as a natural sequence.

若當來世，後五百歲，其有眾生，得聞是經，信解受持，是人則為第一希有。
If, in future ages, disciples destined to hear this Scripture, likewise believe, understand, and observe its precepts, their merit will incite the highest wonder and praise.

何以故？此人無我相、人相、眾生相、壽者相。
And why? Because, the minds of those disciples will have outgrown such arbitrary ideas of phenomena as an entity, a being, a living being, or a personality.

所以者何？我相即是非相，人相、眾生相、壽者相，即是非相。
And why? Because, the entity is in reality non-entity; and a being, a living being, or a personality, are ideas equally nebulous and hypothetical.

何以故？離一切諸相，則名諸佛。
Wherefore, discarding every arbitrary idea of phenomena, the wise and wholly enlightened were severally designated Buddha."

佛告須菩提：如是，如是！若復有人得聞是經，不驚、不怖、不畏，當知是人甚為希有。
The Lord Buddha, assenting, said unto Subhuti: "If, in future ages, disciples destined to hear this Scripture, neither become perturbed by its extreme modes of thought, nor alarmed by its lofty sentiments, nor apprehensive about realising its high ideals — these disciples also, by their intrinsic merit, will incite superlative wonder and praise."

何以故？須菩提！如來說第一波羅蜜，即非第一波羅蜜，是名第一波羅蜜。
"Subhuti, what the Lord Buddha referred to as the first Paramita (charity), is not in reality the first Paramita, it is merely termed the first Paramita."

須菩提！忍辱波羅蜜，如來說非忍辱波羅蜜。
"Subhuti, regarding the third Paramita (endurance), it is not in reality a Paramita, it is merely termed a Paramita.

何以故？須菩提！如我昔為歌利王割截身體，我於爾時，無我相、無人相、無眾生相、無壽者相。
And why? Because, in a previous life, when the Prince of Kalinga ('Kaliradja') severed the flesh from my limbs and body, at that time I was oblivious to such arbitrary ideas of phenomena as an entity, a being, a living being, or a personality.

何以故？我於往昔節節支解時，若有我相、人相、眾生相、壽者相，應生瞋恨。
And why? Because, upon that occasion, when my limbs and body were rent asunder, had I not been oblivious to such arbitrary ideas as an entity, a being, a living being, or a personality, there would have originated within my mind, feelings of anger and resentment."

須菩提！又念過去於五百世作忍辱仙人，於爾所世，無我相、無人相、無眾生相、無壽者相。
"Subhuti, five hundred incarnations ago, I recollect that as a recluse practising the ordinances of the Kshanti-Paramita, even then I had no such arbitrary ideas as an entity, a being, a living being, or a personality.

是故，須菩提！菩薩應離一切相，
Therefore, Subhuti, an enlightened disciple ought to discard as being unreal and illusive, every conceivable form of phenomena.

發阿耨多羅三藐三菩提心，不應住色生心，不應住聲、香、味、觸、法生心，應生無所住心。
In aspiring to supreme spiritual wisdom, the mind ought to be insensible to every sensuous influence, and independent of everything pertaining to sound, odour, taste, touch, or Law. There ought to be cultivated a condition of complete independence of mind;

若心有住，即為非住。是故佛說：菩薩心不應住色布施。
because, if the mind is depending upon any external aid, it is obviously deluded — there is in reality nothing external to depend upon. Therefore, the Lord Buddha declared that in the exercise of charity, the mind of an enlightened disciple ought not to depend upon any form of phenomena.

須菩提！菩薩為利益一切眾生故，應如是布施。
Subhuti, an enlightened disciple desirous to confer benefits upon the whole realm of being, ought thus to be animated in the exercise of charity."

如來說：一切諸相，即是非相；又說：一切眾生，即非眾生。
The Lord Buddha, in declaring the "unreality of phenomena," also affirmed "that the whole realm of sentient life is ephemeral and illusory."

須菩提！如來是真語者、實語者、如語者、不誑語者、不異語者。
"Subhuti, the sayings of the Lord Buddha are true, credible, and immutable. His utterances are neither extravagant nor chimerical.

須菩提！如來所得法，此法無實無虛。
Subhuti, the plane of thought to which the Lord Buddha attained, cannot be explained in terms synonymous with reality or non-reality."

須菩提！若菩薩心住於法而行布施，如人入闇，則無所見；
"Subhuti, in the exercise of charity, if the mind of an enlightened disciple is not independent of every Law, he is like unto a person having entered impenetrable darkness, and to whom every object is invisible.

若菩薩心不住法而行布施，如人有目，日光明照，見種種色。
But an enlightened disciple, discharging the exercise of charity with a mind independent of every Law, is like unto a person having the power of vision, in the meridian glory of the sunlight, and to whom every object is visible."

須菩提！當來之世，若有善男子、善女人，能於此經受持讀誦，
"Subhuti, in future ages, if a good disciple, whether man or woman, rigorously studies and observes the text of this Scripture;

則為如來以佛智慧，悉知是人，悉見是人，皆得成就無量無邊功德。
the Lord Buddha, by means of his Buddhic wisdom, entirely knows and perceives that for such a disciple there is reserved a cumulative merit, immeasurable and illimitable."

§15
須菩提！若有善男子、善女人，初日分以恆河沙等身布施，中日分復以恆河沙等身布施，後日分亦以恆河沙等身布施，
The Lord Buddha addressed Subhuti, saying: "If a good disciple, whether man or woman, in the morning, at noonday, and at eventide, sacrificed lives innumerable as the sands of the Ganges,

如是無量百千萬億劫以身布施；若復有人，聞此經典，信心不逆，其福勝彼。
and thus without intermission throughout infinite ages; and if another disciple, hearing this Scripture proclaimed, steadfastly believed it, his felicity would be appreciably greater than the other.

何況書寫、受持、讀誦、為人解說？
But how much greater must be the felicity of a disciple who transcribes the sacred text, observes its precepts, studies its Laws, and repeats the Scripture that others may be edified thereby?"

須菩提！以要言之，是經有不可思議、不可稱量、無邊功德。
"Subhuti, the relative importance of this Scripture may thus be summarily stated: its truth is infinite; its worth incomparable; and its merit interminable."

如來為發大乘者說，為發最上乘者說。
"The Lord Buddha delivered this Scripture specifically for those who are entered upon the path which leads to Nirvana, and for those who are attaining to the ultimate plane of Buddhic thought.

若有人能受持讀誦，廣為人說，如來悉知是人，悉見是人，皆得成就不可量、不可稱、無有邊、不可思議功德。
If a disciple rigorously observes, studies, and widely disseminates the knowledge of this Scripture, the Lord Buddha entirely knows and perceives that for such an one there will be a cumulative merit, immeasurable, incomparable, illimitable, and inconceivable.

如是人等，即為荷擔如來阿耨多羅三藐三菩提。
All such disciples will be endowed with transcendent Buddhic wisdom and enlightenment.

何以故？須菩提！若樂小法者，著我見、人見、眾生見、壽者見，則於此經，不能聽受讀誦、為人解說。
And why? Because, Subhuti, if a disciple takes pleasure in a narrow or exclusive form of the Law, he cannot receive with gratification the instruction of this Scripture, or delight in its study, or fervently explain it to others.

須菩提！在在處處，若有此經，一切世間天、人、阿修羅，所應供養。
Subhuti, in whatever place there is a repository for this Scripture, the whole realm of spiritual beings ought to adore it;

當知此處，則為是塔，皆應恭敬，作禮圍繞，以諸華香而散其處。
and reverencing it as a sacred shrine, ceremoniously surround it, scattering profusely sweet-scented flowers, and pure odours of fragrant incense."

§16
復次，須菩提！善男子、善女人，受持讀誦此經，若為人輕賤，是人先世罪業，應墮惡道，
The Lord Buddha, continuing, addressed Subhuti, saying: "If a good disciple, whether man or woman, devoted to the observance and study of this Scripture, is thereby despised, or lightly esteemed, it is because that in a previous life there had been committed some grievous transgression, followed now by inexorable retribution.

以今世人輕賤故，先世罪業則為消滅，當得阿耨多羅三藐三菩提。
But, although in this life despised or lightly esteemed, the compensating merit thus acquired will cause the transgression of a former life to be fully expiated, and the disciple adequately recompensed by the attainment of supreme spiritual wisdom."

須菩提！我念過去無量阿僧祇劫，於然燈佛前，得值八百四千萬億那由他諸佛，悉皆供養承事，無空過者。
"Furthermore, Subhuti, numberless ages ago, I recollect that before the advent of Dipankara Buddha, there were myriad Buddhas before whom I served and received religious instruction, my conduct being entirely blameless and without reproach.

若復有人，於後末世，能受持讀誦此經，所得功德，
But, in the ages to come, if a disciple be enabled to rigorously observe and to study the text of this Scripture,

於我所供養諸佛功德，百分不及一，千萬億分，乃至算數譬喻所不能及。
the merit thus acquired will so far exceed the measure of my merit in the service of those myriad Buddhas, that it cannot be stated in terms of proportion, nor comprehended by means of any 'analogy.'"

須菩提！若善男子、善女人，於後末世，有受持讀誦此經，所得功德，我若具說者，
"Again, Subhuti, in future ages, if a good disciple, whether man or woman, be enabled to rigorously observe and to study consecutively the texts of this Scripture, were I to elaborate either the nature or extent of this merit,

或有人聞，心則狂亂，狐疑不信。
those who heard it might become delirious, or entirely doubt its credibility.

須菩提！當知是經義不可思議，果報亦不可思議。
Subhuti, it is necessary to realise, that as the meaning of this Scripture is beyond ordinary comprehension, the scope of its fruitful rewards is equally incomprehensible."

§17
爾時，須菩提白佛言：世尊！善男子、善女人，發阿耨多羅三藐三菩提心，云何應住？云何降伏其心？
Upon that occasion, the venerable Subhuti addressed the Lord Buddha, saying: "Honoured of the Worlds! if a good disciple, whether man or woman, having desired to attain to supreme spiritual wisdom, what immutable Law shall support the mind of that disciple, and bring into subjection every inordinate desire?"

佛告須菩提：善男子、善女人，發阿耨多羅三藐三菩提心者，當生如是心：
The Lord Buddha replied, saying: "A good disciple, whether man or woman, ought thus to habituate his mind:

我應滅度一切眾生；滅度一切眾生已，而無有一眾生實滅度者。
'I must become oblivious to every idea of sentient life; and having become oblivious to every idea of sentient life, there is no one to whom the idea of sentient life has become oblivious.'

何以故？須菩提！若菩薩有我相、人相、眾生相、壽者相，則非菩薩。
And why? Because, Subhuti, if an enlightened disciple retains within his mind such arbitrary ideas of sentient life as an entity, a being, a living being, or a personality, he has not attained to supreme spiritual wisdom.

所以者何？須菩提！實無有法發阿耨多羅三藐三菩提心者。
And why? Because, Subhuti, there is no Law by means of which a disciple may be defined as one having obtained supreme spiritual wisdom."

須菩提！於意云何？如來於然燈佛所，有法得阿耨多羅三藐三菩提不？
The Lord Buddha addressed Subhuti, saying: "What think you? When the Lord Buddha was a disciple of Dipankara Buddha, was there bequeathed to him any Law whereby he attained to supreme spiritual wisdom?"

不也，世尊！如我解佛所說義，佛於然燈佛所，無有法得阿耨多羅三藐三菩提。
Subhuti replied, saying: "No! Honoured of the Worlds! inasmuch as I am able to comprehend the meaning of the Lord Buddha's discourse, when the Lord Buddha was a disciple of Dipankara Buddha, there was no Law bequeathed to him whereby he attained to supreme spiritual wisdom."

佛言：如是，如是！須菩提！實無有法，如來得阿耨多羅三藐三菩提。
The Lord Buddha endorsed these words, saying: "Truly there is no Law by means of which the Lord Buddha obtained supreme spiritual wisdom.

須菩提！若有法如來得阿耨多羅三藐三菩提者，然燈佛即不與我授記：汝於來世，當得作佛，號釋迦牟尼。
Subhuti, if there existed a Law by means of which the Lord Buddha obtained supreme spiritual wisdom, Dipankara Buddha would not have foretold at my initiation, 'In future ages thou shalt become Sakyamuni Buddha.'

以實無有法得阿耨多羅三藐三菩提，是故然燈佛與我授記，作是言：汝於來世，當得作佛，號釋迦牟尼。
But, in reality, there is no Law by means of which supreme spiritual wisdom can be obtained. Therefore, at my initiation, Dipankara Buddha foretold concerning me, 'In future ages, thou shalt become Sakyamuni Buddha.'

何以故？如來者，即諸法如義。
And why? Because, in the word Buddha every Law is summarily and intelligibly comprehended."

若有人言：如來得阿耨多羅三藐三菩提。須菩提！實無有法，佛得阿耨多羅三藐三菩提。
"If a disciple affirmed that the Lord Buddha attained to supreme spiritual wisdom, it is necessary to state that there is no Law whereby this condition of mind can be realised.

須菩提！如來所得阿耨多羅三藐三菩提，於是中無實無虛。
The supreme spiritual wisdom to which the Lord Buddha attained, cannot, in its essence, be defined as real or unreal.

是故如來說：一切法皆是佛法。
Thus, the Lord Buddha declared that the ordinarily accepted term, 'the Buddhic Law,' is synonymous with every moral and spiritual Law.

須菩提！所言一切法者，即非一切法，是故名一切法。
Subhuti, what are ordinarily declared to be 'systems of Law,' are not in reality 'systems of Law,' they are merely termed 'systems of Law.'"

須菩提！譬如人身長大。須菩提言：世尊！如來說人身長大，則為非大身，是名大身。
The Lord Buddha enquired of Subhuti, saying: "Can you imagine a man having a great physical body?" Subhuti replied, saying: "The Lord Buddha, discoursing upon the proportions of a physical body, did not maintain for these any real greatness, therefore it is merely termed 'a great body.'"

須菩提！菩薩亦如是。若作是言：我當滅度無量眾生，則不名菩薩。
The Lord Buddha, thereupon, addressed Subhuti, saying: "Thus it is with an enlightened disciple: if he were to expatiate after this manner, 'I must become oblivious to every idea of sentient life,' he could not be described as fully enlightened.

何以故？須菩提！實無有法名為菩薩。
And why? Because, there is no Law whereby a disciple can be approved as 'fully enlightened.'

是故佛說：一切法無我、無人、無眾生、無壽者。
Therefore, the Lord Buddha declared that within the realm of spiritual Law, there is neither an entity, a being, a living being, nor a personality."

須菩提！若菩薩作是言：我當莊嚴佛土，是不名菩薩。
The Lord Buddha addressed Subhuti, saying: "If an enlightened disciple were to speak in this wise, 'I shall create numerous Buddhist kingdoms,' he could not be designated 'fully enlightened.'

何以故？如來說莊嚴佛土者，即非莊嚴，是名莊嚴。
And why? Because, the Lord Buddha, discoursing upon 'creating numerous Buddhist kingdoms,' did not affirm the idea of creating numerous 'material' Buddhist kingdoms, hence the 'creation of numerous Buddhist kingdoms' is merely a figure of speech.

須菩提！若菩薩通達無我法者，如來說名真是菩薩。
Subhuti, the Lord Buddha declared that a disciple may be regarded as 'truly enlightened,' whose mind is thoroughly imbued with the Law of non-individuality."

§18
須菩提！於意云何？如來有肉眼不？如是，世尊！如來有肉眼。
The Lord Buddha enquired of Subhuti, saying: "What think you? Does the Lord Buddha possess the physical eye?" Subhuti assented, saying: "Honoured of the Worlds! the Lord Buddha truly possesses the physical eye."

須菩提！於意云何？如來有天眼不？如是，世尊！如來有天眼。
The Lord Buddha enquired of Subhuti, saying: "What think you? Does the Lord Buddha possess the divine or spiritual eye?" Subhuti assented, saying: "Honoured of the Worlds! the Lord Buddha truly possesses the divine or spiritual eye."

須菩提！於意云何？如來有慧眼不？如是，世尊！如來有慧眼。
The Lord Buddha enquired of Subhuti, saying: "What think you? Does the Lord Buddha possess the eye of wisdom?" Subhuti assented, saying: "Honoured of the Worlds! the Lord Buddha truly possesses the eye of wisdom."

須菩提！於意云何？如來有法眼不？如是，世尊！如來有法眼。
The Lord Buddha enquired of Subhuti, saying: "What think you? Does the Lord Buddha possess the eye of truth?" Subhuti assented, saying: "Honoured of the Worlds! the Lord Buddha truly possesses the eye of truth."

須菩提！於意云何？如來有佛眼不？如是，世尊！如來有佛眼。
The Lord Buddha enquired of Subhuti, saying: "What think you? Does the Lord Buddha possess the Buddhic eye?" Subhuti assented, saying: "Honoured of the Worlds! the Lord Buddha truly possesses the Buddhic eye."

須菩提！於意云何？如恆河中所有沙，佛說是沙不？如是，世尊！如來說是沙。
The Lord Buddha enquired of Subhuti, saying: "What think you? Concerning the sands of the Ganges, did the Lord Buddha declare that these were grains of sand?" Subhuti assenting, said: "Honoured of the Worlds! the Lord Buddha declared that these were grains of sand."

須菩提！於意云何？如一恆河中所有沙，有如是沙等恆河，是諸恆河所有沙數佛世界，如是寧為多不？
The Lord Buddha enquired of Subhuti, saying: "What think you? If there were as many rivers Ganges as there are grains of sand in the Ganges, and if there were as many Buddhist worlds as the grains of sand in those innumerable rivers, would these Buddhist worlds be numerous?"

甚多，世尊！佛告須菩提：爾所國土中，所有眾生，若干種心，如來悉知。
Subhuti replied, saying: "Honoured of the Worlds! these Buddhist worlds would be very numerous." The Lord Buddha, continuing, addressed Subhuti, saying: "Within these innumerable worlds, every form of sentient life, with their various mental dispositions, are entirely known to the Lord Buddha.

何以故？如來說諸心，皆為非心，是名為心。
And why? Because, what the Lord Buddha referred to as their 'various mental dispositions,' are not in reality their 'various mental dispositions,' these are merely termed their 'various mental dispositions.'

所以者何？須菩提！過去心不可得，現在心不可得，未來心不可得。
And why? Because, Subhuti, dispositions of mind, or modes of thought, whether relating to the past, the present, or the future, are alike unreal and illusory."

§19
須菩提！於意云何？若有人滿三千大千世界七寶，以用布施，是人以是因緣，得福多不？
The Lord Buddha addressed Subhuti, saying: "What think you? If a disciple, having obtained all the treasures of this universe, were to bestow these in the exercise of charity, would such a disciple consequently enjoy a considerable merit?"

如是，世尊！此人以是因緣，得福甚多。
Subhuti assenting, said: "Honoured of the Worlds! such a disciple would consequently enjoy a very considerable merit."

須菩提！若福德有實，如來不說得福德多；以福德無故，如來說得福德多。
The Lord Buddha thereupon addressed Subhuti, saying: "If there were any real or permanent quality in merit, the Lord Buddha would not have spoken of such merit as 'considerable.' It is because there is neither a tangible nor material quality in merit, that the Lord Buddha referred to the merit of that disciple as 'considerable.'"

§20
須菩提！於意云何？佛可以具足色身見不？
The Lord Buddha addressed Subhuti, saying: "What think you? Can the Lord Buddha be perceived by means of his perfect material body?"

不也，世尊！如來不應以具足色身見。何以故？如來說具足色身，即非具足色身，是名具足色身。
Subhuti replied, saying: "Honoured of the Worlds! it is improbable that the Lord Buddha can be perceived by means of his perfect material body. And why? Because, what the Lord Buddha referred to as a 'perfect material body,' is not in reality a 'perfect material body,' it is merely termed a 'perfect material body.'"

須菩提！於意云何？如來可以具足諸相見不？
The Lord Buddha addressed Subhuti, saying: "What think you? Can the Lord Buddha be perceived by means of any physical phenomena?"

不也，世尊！如來不應以具足諸相見。何以故？如來說諸相具足，即非諸相具足，是名諸相具足。
Subhuti replied, saying: "Honoured of the Worlds! it is improbable that the Lord Buddha can be perceived by means of any physical phenomena. And why? Because, what the Lord Buddha referred to as 'physical phenomena,' are not in reality 'physical phenomena,' these are merely termed 'physical phenomena.'"

§21
須菩提！汝勿謂如來作是念：我當有所說法。莫作是念！
The Lord Buddha addressed Subhuti, saying: "Do not affirm that the Lord Buddha thinks thus within himself, 'I ought to promulgate a system of Law or doctrine.' Have no such irrelevant thought!

何以故？若人言如來有所說法，即為謗佛，不能解我所說故。
And why? Because, if a disciple affirmed that the Lord Buddha promulgated a system of Law or doctrine, he would defame the Lord Buddha, being manifestly unable to understand the purport of my instruction.

須菩提！說法者，無法可說，是名說法。
Subhuti, regarding the promulgation of a 'system of Law or doctrine,' there is in reality no 'system of Law or doctrine' to promulgate, it is merely termed a 'system of Law or doctrine.'"

爾時，慧命須菩提白佛言：世尊！頗有眾生，於未來世，聞說是法，生信心不？
Upon that occasion, the virtuous and venerable Subhuti enquired of the Lord Buddha, saying: "Honoured of the Worlds! in ages to come, will sentient beings destined to hear this Law, engender within their minds the essential elements of faith?"
NOTE: This passage (爾時，慧命須菩提… 是名眾生, 62 characters) is not in the earliest copies of Kumārajīva's version; it was added from Bodhiruci's translation and is chanted in the modern liturgy.

佛言：須菩提！彼非眾生，非不眾生。
The Lord Buddha replied, saying: "Subhuti, it cannot be asserted that these are sentient beings, or that these are not sentient beings.

何以故？須菩提！眾生眾生者，如來說非眾生，是名眾生。
And why? Because, Subhuti, regarding 'sentient beings,' the Lord Buddha declared that in reality these are not 'sentient beings,' they are merely termed 'sentient beings.'"

§22
須菩提白佛言：世尊！佛得阿耨多羅三藐三菩提，為無所得耶？
Subhuti enquired of the Lord Buddha, saying: "Honoured of the Worlds! did the Lord Buddha, in attaining to supreme spiritual wisdom, obtain nothing of a real or tangible nature?"

佛言：如是，如是！須菩提！我於阿耨多羅三藐三菩提，乃至無有少法可得，是名阿耨多羅三藐三菩提。
The Lord Buddha replied, saying: "In attaining to supreme spiritual wisdom, not a vestige of Law or doctrine was obtained, and therefore it is termed 'supreme spiritual wisdom.'"

§23
復次，須菩提！是法平等，無有高下，是名阿耨多羅三藐三菩提。
The Lord Buddha addressed Subhuti, saying: "This Law is coherent and indivisible, it is neither 'above' nor 'below,' therefore it is termed 'supreme spiritual wisdom.'

以無我、無人、無眾生、無壽者，修一切善法，則得阿耨多羅三藐三菩提。
It excludes such arbitrary ideas as an entity, a being, a living being, or a personality; but includes every Law pertaining to the cultivation of goodness.

須菩提！所言善法者，如來說即非善法，是名善法。
Subhuti, what were referred to as 'Laws pertaining to goodness,' these the Lord Buddha declared are not in reality 'Laws pertaining to goodness,' they are merely termed 'Laws pertaining to goodness.'"

§24
須菩提！若三千大千世界中所有諸須彌山王，如是等七寶聚，有人持用布施；
The Lord Buddha addressed Subhuti, saying: "If within this universe of universes, the seven treasures were heaped together, forming as many great elevations as there are Sumerus, prince of mountains, and these treasures bestowed entirely in the exercise of charity;

若人以此般若波羅蜜經，乃至四句偈等，受持讀誦，為他人說，
and if a disciple were to select a stanza of this Scripture, rigorously observe it, and diligently explain it to others,

於前福德，百分不及一，百千萬億分，乃至算數譬喻所不能及。
the merit thus obtained would so far exceed the former excellence, that it cannot be stated in terms of proportion, nor comprehended by any analogy."

§25
須菩提！於意云何？汝等勿謂如來作是念：我當度眾生。
The Lord Buddha addressed Subhuti, saying: "What think you? You disciples, do not affirm that the Lord Buddha reflects thus within himself, 'I bring salvation to every living being.'

須菩提！莫作是念！何以故？實無有眾生如來度者。
Subhuti, entertain no such delusive thought! And why? Because, in reality there are no living beings to whom the Lord Buddha can bring salvation.

若有眾生如來度者，如來即有我、人、眾生、壽者。
If there were living beings to whom the Lord Buddha could bring salvation, the Lord Buddha would necessarily assume the reality of such arbitrary concepts as an entity, a being, a living being, and a personality.

須菩提！如來說有我者，則非有我，而凡夫之人以為有我。
Subhuti, what the Lord Buddha adverted to as an entity, is not in reality an entity; it is only understood to be an entity, and believed in as such, by the common, uneducated people.

須菩提！凡夫者，如來說則非凡夫，是名凡夫。
Subhuti, what are ordinarily referred to as the 'common, uneducated people,' these the Lord Buddha declared to be not merely 'common, uneducated people.'"

§26
須菩提！於意云何？可以三十二相觀如來不？
The Lord Buddha addressed Subhuti, saying: "Can the Lord Buddha be perceived by means of his thirty-two bodily distinctions?"

須菩提言：如是，如是！以三十二相觀如來。
Subhuti replied, saying: "Even so, the Lord Buddha can be perceived by means of his thirty-two bodily distinctions."

佛言：須菩提！若以三十二相觀如來者，轉輪聖王即是如來。
The Lord Buddha, continuing, said unto Subhuti: "If by means of his thirty-two bodily distinctions it were possible to perceive the Lord Buddha, then the Lord Buddha would merely resemble one of the great wheel-turning kings."

須菩提白佛言：世尊！如我解佛所說義，不應以三十二相觀如來。
Subhuti thereupon addressed the Lord Buddha, saying: "Honoured of the Worlds! According as I am able to interpret the Lord Buddha's instruction, it is improbable that the Lord Buddha may be perceived by means of his thirty-two bodily distinctions."

爾時，世尊而說偈言：若以色見我，以音聲求我，
Thereafter, the "Honoured of the Worlds" delivered this sublime Gatha: "I am not to be perceived by means of any visible form, / Nor sought after by means of any audible sound;

是人行邪道，不能見如來。
Whosoever walks in the way of iniquity, / Cannot perceive the blessedness of the Lord Buddha."

§27
須菩提！汝若作是念：如來不以具足相故，得阿耨多羅三藐三菩提。
The Lord Buddha said unto Subhuti: "If you think thus within yourself 'The Lord Buddha did not, by means of his perfect bodily distinctions, obtain supreme spiritual wisdom,'

須菩提！莫作是念：如來不以具足相故，得阿耨多羅三藐三菩提。
Subhuti, have no such deceptive thought!

須菩提！汝若作是念：發阿耨多羅三藐三菩提心者，說諸法斷滅。莫作是念！
Or if you think thus within yourself, 'In obtaining supreme spiritual wisdom, the Lord Buddha declared the abrogation of every Law,' Subhuti, have no such delusive thought!

何以故？發阿耨多羅三藐三菩提心者，於法不說斷滅相。
And why? Because, those disciples who obtain supreme spiritual wisdom, neither affirm the abrogation of any Law, nor the destruction of any distinctive quality of phenomena."

§28
須菩提！若菩薩以滿恆河沙等世界七寶，持用布施；
The Lord Buddha addressed Subhuti, saying: "If an enlightened disciple, in the exercise of charity, bestowed as considerable an amount of the seven treasures as might fill worlds numerous as the sands of the Ganges;

若復有人，知一切法無我，得成於忍，此菩薩勝前菩薩所得功德。
and if a disciple, realising that within the meaning and purport of the Law, there is no abstract individual existence, perfects himself in the virtue of endurance, this latter disciple will have a cumulative merit, relatively greater than the other.

何以故？須菩提！以諸菩薩不受福德故。
And why? Because, enlightened disciples are entirely unaffected by considerations of 'reward or merit.'"

須菩提白佛言：世尊！云何菩薩不受福德？
Subhuti thereupon enquired of the Lord Buddha, saying: "Honoured of the Worlds! in what respect are enlightened disciples unaffected by considerations of 'reward or merit'?"

須菩提！菩薩所作福德，不應貪著，是故說不受福德。
The Lord Buddha replied, saying: "Enlightened disciples do not aspire, in a spirit of covetousness, to rewards commensurate with their merit; therefore, I declare that they are entirely unaffected by considerations of 'reward or merit.'"

§29
須菩提！若有人言：如來若來、若去、若坐、若臥，是人不解我所說義。
The Lord Buddha addressed Subhuti, saying: "If a disciple asserts that the Lord Buddha comes or goes, sits or reclines, obviously he has not understood the meaning of my discourse.

何以故？如來者，無所從來，亦無所去，故名如來。
And why? Because, the idea 'Buddha' implies neither coming from anywhere, nor going to anywhere, and hence the synonym 'Buddha!'"

§30
須菩提！若善男子、善女人，以三千大千世界碎為微塵，於意云何？是微塵眾，寧為多不？
The Lord Buddha addressed Subhuti, saying: "If a good disciple, whether man or woman, were to take infinite worlds and 'reduce' them to minute particles of dust; what think you, would the aggregate of all those particles of dust be great?"

須菩提言：甚多，世尊！何以故？若是微塵眾實有者，佛則不說是微塵眾。
Subhuti replied, saying: "Honoured of the Worlds! the aggregate of all those particles of dust would be exceedingly great. And why? Because, if all those were in reality 'minute particles of dust,' the Lord Buddha would not have declared them to be 'minute particles of dust.'

所以者何？佛說微塵眾，即非微塵眾，是名微塵眾。
And why? Because, the Lord Buddha, discoursing upon 'minute particles of dust,' declared that in reality those are not 'minute particles of dust,' they are merely termed 'minute particles of dust.'"

世尊！如來所說三千大千世界，則非世界，是名世界。
Subhuti continuing, addressed the Lord Buddha, saying: "Honoured of the Worlds! what the Lord Buddha discoursed upon as 'infinite worlds,' these are not in reality 'infinite worlds,' they are merely termed 'infinite worlds.'

何以故？若世界實有者，即是一合相。
And why? Because, if these were in reality 'infinite worlds,' there would of necessity be unity and eternity of matter.

如來說一合相，則非一合相，是名一合相。
But the Lord Buddha, discoursing upon the 'unity and eternity of matter,' declared that there is neither 'unity' nor 'eternity of matter,' therefore it is merely termed 'unity and eternity of matter.'"

須菩提！一合相者，則是不可說，但凡夫之人貪著其事。
The Lord Buddha thereupon declared unto Subhuti, "Belief in the unity or eternity of matter is incomprehensible; and only common, worldly-minded people, for purely materialistic reasons, covet this hypothesis."

§31
須菩提！若人言：佛說我見、人見、眾生見、壽者見。須菩提！於意云何？是人解我所說義不？
The Lord Buddha addressed Subhuti, saying: "If a disciple affirmed that the Lord Buddha enunciated a belief that the mind can comprehend the idea of an entity, a being, a living being, or a personality; what think you, Subhuti, would that disciple be interpreting aright the meaning of my discourse?"

不也，世尊！是人不解如來所說義。
Subhuti replied, saying: "Honoured of the Worlds! that disciple would not be interpreting aright the meaning of the Lord Buddha's discourse.

何以故？世尊說我見、人見、眾生見、壽者見，即非我見、人見、眾生見、壽者見，是名我見、人見、眾生見、壽者見。
And why? Because, Honoured of the Worlds! discoursing upon comprehending such ideas as an entity, a being, a living being, and a personality, it was declared that these are entirely unreal and illusive, and therefore they are merely termed an entity, a being, a living being, and a personality."

須菩提！發阿耨多羅三藐三菩提心者，於一切法，應如是知，如是見，如是信解，不生法相。
The Lord Buddha thereafter addressed Subhuti, saying: "Those who aspire to the attainment of supreme spiritual wisdom ought thus to know, believe in, and interpret phenomena. They ought to eliminate from their minds every tangible evidence of every visible object.

須菩提！所言法相者，如來說即非法相，是名法相。
Subhuti, concerning 'visible objects,' the Lord Buddha declared that these are not really 'visible objects,' they are merely termed 'visible objects.'"

§32
須菩提！若有人以滿無量阿僧祇世界七寶，持用布施；
The Lord Buddha addressed Subhuti, saying: "If a disciple, having immeasurable spheres filled with the seven treasures, bestowed these in the exercise of charity;

若有善男子、善女人，發菩提心者，持於此經，乃至四句偈等，受持讀誦，為人演說，其福勝彼。
and if a disciple, whether man or woman, having aspired to supreme spiritual wisdom, selected from this Scripture a stanza comprising four lines, then rigorously observed it, studied it, and diligently explained it to others; the cumulative merit of such a disciple would be relatively greater than the other."

云何為人演說？不取於相，如如不動。
"In what attitude of mind should it be diligently explained to others? Not assuming the permanency or the reality of earthly phenomena, but in the conscious blessedness of a mind at perfect rest.

何以故？一切有為法，如夢、幻、泡、影，如露亦如電，應作如是觀。
And why? Because, the phenomena of life may be likened unto a dream, a phantasm, a bubble, a shadow, the glistening dew, or lightning flash, and thus they ought to be contemplated."

佛說是經已，長老須菩提，及諸比丘、比丘尼、優婆塞、優婆夷，
When the Lord Buddha concluded his enunciation of this Scripture, the venerable Subhuti, the monks, nuns, lay-brethren and sisters,

一切世間天、人、阿修羅，聞佛所說，皆大歡喜，信受奉行。
all mortals, and the whole realm of spiritual beings, rejoiced exceedingly, and consecrated to its practice, they received it and departed.
'''

ED_NOTE = "English for this segment supplied by the editor (not in Gemmell 1912)."


def parse(data):
    segs, sec = [], None
    for block in data.strip().split('\n\n'):
        lines = [l for l in block.strip().split('\n') if l.strip()]
        if lines[0].startswith('§'):
            sec = int(lines[0][1:]); lines = lines[1:]
        zh, en = lines[0].strip(), lines[1].strip()
        notes = []
        if sec is not None:
            code, name = SECTIONS[sec]
            notes.append(f"Section {sec} ({code}): {name}")
            sec = None
        ed = False
        for l in lines[2:]:
            if l.startswith('NOTE: '):
                notes.append(l[6:].strip())
            elif l.strip() == 'ED':
                ed = True
            else:
                raise ValueError(l)
        if ed:
            notes.append(ED_NOTE)
        assert '§' not in zh and re.search(r'[一-鿿]', zh) and not re.search(r'[一-鿿]', en), block
        segs.append(S(zh, en, ' '.join(notes) or None))
    return segs


segs = parse(DATA)
assert sum(1 for s in segs if (s['note'] or '').startswith('Section ')) == 32

# Chanting readings (toneless pinyin). derive() keeps only those differing from the default.
pairs = [
 # question-final 不 = fou
 ("可思量不", "ke si liang fou"), ("見如來不", "jian ru lai fou"), ("觀如來不", "guan ru lai fou"),
 ("實信不", "shi xin fou"), ("為多不", "wei duo fou"), ("果不", "guo fou"), ("漢道不", "han dao fou"),
 ("所得不", "suo de fou"), ("佛土不", "fo tu fou"), ("為大不", "wei da fou"), ("福多不", "fu duo fou"),
 ("說法不", "shuo fa fou"), ("眼不", "yan fou"), ("是沙不", "shi sha fou"), ("身見不", "shen jian fou"),
 ("諸相見不", "zhu xiang jian fou"), ("生信心不", "sheng xin xin fou"), ("解我所說義不", "jie wo suo shuo yi fou"),
 ("三菩提不", "san pu ti fou"),
 # names and liturgical readings
 ("祇樹給孤獨園", "qi shu ji gu du yuan"), ("長老", "zhang lao"), ("著衣持缽", "zhuo yi chi bo"),
 ("收衣缽", "shou yi bo"), ("還至本處", "huan zhi ben chu"), ("敷座", "fu zuo"), ("右膝著地", "you xi zhuo di"),
 ("降伏", "xiang fu"), ("唯然", "wei ran"), ("願樂欲聞", "yuan yao yu wen"), ("須陀洹", "xu tuo huan"),
 ("斯陀含", "si tuo han"), ("阿那含", "a na han"), ("樂阿蘭那行", "yao a lan na xing"),
 ("若樂小法者", "ruo yao xiao fa zhe"), ("著我", "zhuo wo"), ("貪著", "tan zhuo"), ("那由他", "na you ta"),
 ("歌利王", "ge li wang"), ("偈", "ji"), ("人身長大", "ren shen chang da"), ("大乘", "da sheng"),
 ("上乘", "shang sheng"), ("優婆塞", "you po sai"), ("阿僧祇", "a seng qi"),
]
readings = derive(pairs)

TEXT_BASIS = (
 "Modern liturgical text (課誦本) of Kumārajīva's version, without the 32 section headings of Prince Zhaoming "
 "(法會因由分第一 etc.), which most temples do not chant; each heading is given in note.en of the first segment of its "
 "section (modern names; the Ming text has 善現起請分 for §2). Not included: the opening rites (淨口業真言, 奉請八金剛/四菩薩, 云何梵, 開經偈) and the closing title, 真言 and 金剛讚. "
 "Basis: CBETA T08n0235, character-diffed against CBETA J19nB044 諸經日誦集要 (Ming liturgy) and three modern online "
 "transcriptions of the 32-section 流通本 (amtb.tw 09-23g PDF; 6laws.net 金剛經; Project Gutenberg #24098). Rule used: "
 "where Ming and Taishō differ in wording, follow the Ming liturgy, unless all three modern transcriptions agree with "
 "the Taishō; where all three modern transcriptions agree on a reading, follow them. "
 "Ming liturgy readings adopted against the Taishō (all also in the modern texts): 云何應住 in §2 (Taishō 應云何住; one "
 "modern text also has 應云何住); 而實無不來 (§9); 世尊！我不作是念 (§9); 不也，世尊！如來在然燈佛所 (§10); 即非莊嚴 (§10); "
 "即為有佛 (§12); 即非般若波羅蜜，是名般若波羅蜜 (§13); 即非第一波羅蜜 (§14); 菩薩為利益一切眾生故 (§14); "
 "又說一切眾生，即非眾生 (§14); 發阿耨多羅三藐三菩提心者，當生如是心 and 實無有法發阿耨多羅三藐三菩提心者 (§17); "
 "授記 ×2 (§17, Taishō 受記); 如恆河中所有沙 (§18, adds 如); 佛言：如是，如是 (§22); 如來說即非善法 (§23); "
 "如來說則非凡夫，是名凡夫 (§25); 發阿耨多羅三藐三菩提心者，說諸法斷滅 (§27, adds 心, no 相); 七寶持用布施 and "
 "何以故？須菩提！以諸菩薩不受福德故 (§28); 須菩提言：甚多，世尊 (§30); 不也，世尊！是人不解 (§31); 發菩提心者 (§32, Taishō 發菩薩心者). "
 "Kept as in the Taishō because all three modern texts have it, against the Ming: 若非有想非無想 (§3; Ming 若非有想、若非無想); "
 "此人無我相、人相、眾生相、壽者相 (§14; Ming 無我相、無人相、無眾生相、無壽者相). "
 "Modern reading where all three modern texts agree against both Taishō and Ming: 即 for 則 in 即見如來 (§5), "
 "即為著我人眾生壽者 (§6), 即生實相 (§14), 即為非住 (§14), 即為荷擔 (§15), 然燈佛即不與我授記 (§17), "
 "如來即有我人眾生壽者 (§25), 轉輪聖王即是如來 (§26), 即非微塵眾 and 即是一合相 (§30); 有如是沙等恆河 (§18; Taishō "
 "有如是等恆河, Ming 所有沙數，如是沙等恆河); 即非諸相具足 (§20; Taishō and Ming 即非具足). "
 "Not adopted (modern texts divided, and absent from both Taishō and Ming): 是名忍辱波羅蜜 and 如來所得此法 (§14). "
 "Modern Taiwan-standard glyphs: 恆 (Taishō/Ming 恒), 缽 (Taishō 鉢), 祇 (Ming 祗), 陀 (Ming 阤), 濕 (Ming 溼), 算 (Ming 筭), "
 "修 in 阿修羅 (Ming 脩), 繞 in 圍繞 (as Taishō and Ming; the modern texts have the variant 遶). "
 "§21 includes the 62 characters 爾時，慧命須菩提白佛言… 是名眾生, added from Bodhiruci's version and chanted in the "
 "modern liturgy. Title segment .000 is chanted.")

EN = {"translator": "William Gemmell",
      "source": "The Diamond Sutra (Chin-Kang-Ching) or Prajna-Paramita, London: Kegan Paul, Trench, Trübner, 1912; archive.org cu31924022914588",
      "license": "public-domain", "status": "accredited"}
ed = [i for i, s in enumerate(segs) if ED_NOTE in (s['note'] or '')]
if ed:
    EN["status"] = "draft"
    EN["note"] = "Gemmell 1912 (PD) with editor-supplied English for segments " + ", ".join(f"diamond_sutra.{i:03d}" for i in ed)

emit("diamond_sutra", {"zh": "金剛般若波羅蜜經", "en": "Diamond Sutra"},
     ["金剛經", "金剛般若經", "金剛般若波羅蜜經", "Diamond Sutra", "Vajracchedikā Prajñāpāramitā Sūtra", "Vajracchedika"], "sutra",
     {"canon": "T0235", "translator_zh": "鳩摩羅什", "text_basis": TEXT_BASIS},
     {"en": EN}, segs, readings=readings, first=0)
