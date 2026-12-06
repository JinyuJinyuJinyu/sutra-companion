"""Strip footnote markers / fix OCR errors in joined Gemmell paragraphs (checked against page images)."""
import re, sys
t = open(sys.argv[1]).read()
FIX = [  # literal (old, new), applied in order
 ("+ ;\n\nIHUS have I heard ^ concerning our Lord\n\nBuddha :—", "Thus have I heard concerning our Lord Buddha:—"),
 ("Within the cityhe", "Within the city he"), ("J eta", "Jeta"), ("alms - bowl/", "alms-bowl,"),
 ("Jeta,''", "Jeta,"), ("Sutana,'", "Sutana,"), ("food.'", "food."), ("bestowed.'", "bestowed."), ("meal* ", "meal "),
 ("woman/ seeks", "woman, seeks"), ("wisdom/ what", "wisdom, what"), ('desire ? " \'', 'desire?"'), ('desire ?"i', 'desire?"'),
 ("Scripture,- saying", "Scripture, saying"), ("Nirvana/ Thus", "Nirvana. Thus"), ("charity/ uninfluenced", "charity, uninfluenced"),
 ("phenomena * such", "phenomena such"), ("phenomenal is transient", "phenomena is transient"),
 ("mindi realises", "mind realises"), ("notreal", "not real"), ("Subhuti, / saying", "Subhuti, saying"),
 ('perceived."\'', 'perceived."'), ("concrete\" thoughts", "concrete thoughts"),
 ("Subhuti.the Lord Buddha by hisprescience/", "Subhuti, the Lord Buddha by his prescience,"),
 ("abandoned,' how", "abandoned, how"), ("stanza ' of", "stanza of"), ("Buddha.\"'", "Buddha.\""),
 ("Law,- is", "Law, is"), ("Honouredof", "Honoured of"), ("Mayan Anagami", "May an Anagami"), ("Arhat ' (having", "Arhat (having"),
 ("fruits' commensurate", "fruits commensurate"), ("Law/ and true", "Law, and true"), ("Aranyaka ' ; * but", "Aranyaka'; but"),
 ("phenomena ; hence", "phenomena; hence"), ('a Buddha." \'', 'a Buddha."'), ("Law ? ' \"", "Law?'\""),
 ("thought/ nor", "thought, nor"), ("Paramita * (charity)", "Paramita (charity)"), ("Kshanti-Paramita/ even", "Kshanti-Paramita, even"),
 ("nothing_ external", "nothing external"), ("wisdom,' entirely", "wisdom, entirely"), ("shrine, ' ceremoniously", "shrine, ceremoniously"),
 ("sun-light", "sunlight"), ('foretold" concerning', "foretold concerning"), ("itistermed", "it is termed"),
 ("Subhuti. assented", "Subhuti assented"), ('body .\'\' "', 'body?"'), (" *\n", "\n"), ("merit' thus", "merit thus"),
 ("afifirm", "affirm"), (", (\nand", ", and"), ("Even so/ the", "Even so, the"),
 ("beHeve", "believe"), ("Suhhuti", "Subhuti"), ("objects, \" they", "objects,' they"), ("objects, \"they", "objects,' they"), ("? ■ Not", "? Not"), ("■ Not", "Not"),
 ("[ idea", "idea"), ("i anywhere", "anywhere"), ("; the synonym", "the synonym"),
 ('" / am not', '"I am not'), ("thirty - two", "thirty-two"), ("pre - eminent", "pre-eminent"),
 ("The Trans-cendent", "The Transcendent"), ("beings. ' \" >", "beings.'\""),
]
for a, b in FIX:
    if a not in t:
        print('NOT FOUND:', repr(a))
    t = t.replace(a, b)
# p93 marginal junk
t = re.sub(r"living being, \( and a personality\. Subhuti, what the Lord j Buddha adverted to as an entity, is not in '■ reality an entity ; it is only understood to \| be an entity, and believed in as such, by the S\. common",
           "living being, and a personality. Subhuti, what the Lord Buddha adverted to as an entity, is not in reality an entity; it is only understood to be an entity, and believed in as such, by the common", t)
t = t.replace('^', '')
t = re.sub(r' +([,;:!?.])', r'\1', t)      # "saying :" -> "saying:"
t = re.sub(r'([!?])"', r'\1"', t)
t = re.sub(r' {2,}', ' ', t)
open(sys.argv[2], 'w').write(t)
