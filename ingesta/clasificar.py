"""Cribado y clasificación por reglas. Todo lo que sale de aquí es una propuesta automática, sin validar.

Las listas de palabras son públicas a propósito: cualquiera puede ver por qué entró o no entró una pieza.
"""
import re
from comun import limpiar

I = re.I

# ---------- 1. ¿La IA es el objeto central? ----------
IA_LARGO = re.compile(
    r"artificial intelligence|intelig[eê]ncias? artificia\w+|inteligencias? artificial\w*|intelligences? artificielles?|k[uü]nstliche[rnsm]? intelligenz|intelligenz[ae] artificial[ei]|inte(?:l[·.]?l|ŀl)ig[eè]nci(?:a|es) artificials?|intelixencia artificial|adimen artifizial"
    r"|\bgenerative (?:ai|models?|tools?)\b|\bgenai\b|gen ai\b|\bchat-?gpts?\b|\bchatbots?\b|conversational agents?|\bai (?:act|agents?|companions?|systems?|tools?)\b"
    r"|\bsuper[- ]?intelligen(?:ce|t)\b|\bsuperinteligencias?\b|\bsuperinteligências?\b"  # desde octubre de 2026, el Gobierno de Estados Unidos llama así a la IA
    r"|(?:large )?language models?|modelos? de (?:lenguaje|linguagem)|mod[eè]les? de langage|sprachmodell\w*"
    r"|machine learning|aprendizaje autom[aá]tico|aprendizado de m[aá]quina|apprentissage automatique|maschinelle[sn]? lernen|apprendimento automatico"
    r"|algorithm(?:s|us|en|ic|ically|es|ique|iques|ization)?\b|algorism\w+|algoritm\w+|algor[ií]tm\w+|algorithmisch\w*"
    r"|automated decision|decisi(?:ones|ón) automatizad\w+|decis(?:ões|ão) automatizad\w+|d[eé]cisions? automatis[eé]\w+|decision[ei] automatizzat\w+|automatisierte[nr]? entscheidung\w*|automated (?:hiring|scoring|facial|content)"
    r"|facial recognition|reconocimiento facial|reconhecimento facial|reconnaissance faciale|riconoscimento facciale|gesichtserkennung|predictive policing|deep-?fakes?|ultrafals\w+|synthetic media|recommend(?:er|ation) (?:systems?|algorithms?)|sistemas? de recomendaci[oó]n", I)
IA_SIGLAS = re.compile(r"\b(?:AI|IA|KI|LLMs?|MLLMs?|AGI|GPT-?\d*)\b(?!-?\d|/AN\b)")  # en Estados Unidos, AI/AN son los pueblos indígenas
# «Algoritmo» en sentido de cálculo o de protocolo clínico no cuenta como sistema algorítmico con efectos sociales
FALSO = re.compile(r"(?:genetic|optimi[sz]ation|clustering|sorting|search|numerical|encryption|greedy|heuristic|evolutionary|treatment|diagnostic|surgical|clinical|therapeutic) algorithms?|algoritmos? (?:gen[eé]tic|de optimizaci|quir[uú]rgic|terap[eé]utic|diagn[oó]stic|de tratamiento)", I)


def cuenta_ia(t):
    return max(0, len(IA_LARGO.findall(t)) + len(IA_SIGLAS.findall(t)) - 2 * len(FALSO.findall(t)))


# ---------- 2. ¿De qué trata? Los doce ámbitos ----------
A = {
    1: r"\bworkers?\b|\bworkplaces?\b|\bworkforce|\blabou?r\b(?! intensive)|\bemploy(?:ment|ees?|ers?|ability)\b|\bjobs?\b|\boccupation(?:s|al)?\b|\bwages?\b|\bhiring\b|\brecruit(?:ment|ing|ers?)\b|\bgig (?:work|economy)|platform work|trade unions?|collective bargaining|\bfreelanc|\bmanagers?\b|human resources|unemployment"
       r"|trabajador\w*|\bempleos?\b|\bemplead[oa]s?\b|mercado (?:de trabajo|laboral|de trabalho)|\blaboral(?:es)?\b|sindica(?:l|to)\w*|salari(?:o|al)\w*|trabalhador\w*|\bempregos?\b|recursos human\w+|desempleo|\bemplois?\b|travailleur\w*|march[eé] du travail|salari[eé]\w*|arbeitsmarkt|besch[aä]ftig\w+|arbeitnehm\w+|arbeitspl[aä]tz\w*|lavorator\w+|\blavor(?:o|ativ\w+)\b|occupazion\w+|\barbeits(?:welt|recht|verh[aä]ltnis)\w*|\btravail\b|treballador\w*",
    2: r"inequalit\w+|inequit\w+|digital divide|socioeconomic|social class|\bpoverty|capitalis\w+|political econom\w+|\bcoloni(?:al|z|s)\w*|decolonial\w*|global south|marginali[sz]\w+|\bprecari\w+|monopol\w+|market concentration|big tech|income|\bwealth\b|exploitation|extractivis\w+|stratification"
       r"|desiguald\w+|brecha digital|\bpobreza|clases? social\w*|capitalism\w+|econom[ií]a pol[ií]tica|sur global|sul global|exclusi[oó]n social|exclus[aã]o|precari\w+|in[eé]galit[eé]s?|fracture num[eé]rique|capitalisme|ungleichheit\w*|disuguaglian\w+|desigualt\w+",
    3: r"democra\w+|\belection(?:s)?\b|\belectoral\b|\bvoters?\b|\bvoting\b|public sphere|disinformation|misinformation|fake news|propaganda|journalis\w+|\bnews\b|\bmedia (?:outlets|organi[sz]ations|literacy)|polari[sz]ation|deliberat\w+|content moderation|political (?:communication|participation|parties|campaign\w*|discourse)|\bcivic\b|populis\w+"
       r"|desinformaci[oó]n|elecciones|electoral\w*|esfera p[uú]blica|periodis\w+|medios de comunicaci[oó]n|noticias falsas|desinforma[cç][aã]o|jornalis\w+|elei[cç][oõ]es|d[eé]sinformation|journalis\w+|[eé]lections?|demokrati\w+|desinformation|wahlen\b|giornalis\w+|desinformaci[oó]",
    4: r"human rights|fundamental rights|\bprivacy\b|data protection|\bsurveillance\b|\bpanoptic\w*|\bharassment\b|discriminat\w+|algorithmic (?:bias|fairness|discrimination|justice)|\bfairness\b|\bbias(?:es|ed)?\b|\bjustice\b|\bcourts?\b|\bjudicia\w+|\bjudges?\b|\bpolic(?:e|ing)\b|\bcrim(?:e|es|inal)\b|\bborders?\b|\bmigra(?:nts?|tion)\b|\basylum|\brefugees?\b|biometric\w*|liability|due process|\blaw(?:s|yers?)?\b|\blegal\b"
       r"|derechos (?:humanos|fundamentales|digitales)|\bprivacidad\b|protecci[oó]n de datos|vigilancia|discriminaci[oó]n|sesgos?\b|\bjusticia\b|tribunal\w*|\bjudicial\w*|polic[ií]a\w*|\bpenal\b|fronteras?\b|migra(?:ci[oó]n|ntes?|t[oó]ri\w+)|\bjur[ií]dic\w+|\bderecho\b|direitos (?:humanos|fundamentais)|privacidade|prote[cç][aã]o de dados|discrimina[cç][aã]o|\bjusti[cç]a\b|\bdireito\b|droits (?:humains|fondamentaux|de l)|vie priv[eé]e|protection des donn[eé]es|\bjuridique\w*|\bdroit\b|grundrecht\w*|datenschutz\w*|diskriminier\w+|\brecht(?:s|lich\w*)?\b|\bdiritt\w+|giuridic\w+|protezione dei dati|dati personali|sorveglianza|discriminazion\w+|\bgiustizia\b|[uü]berwachung\w*|\bdret\w*",
    5: r"\beducat\w+|\bteach(?:ers?|ing)\b|\bstudents?\b|\bschool(?:s|ing)?\b|\buniversit(?:y|ies)\b|\bpedagog\w+|\bcurricul\w+|academic (?:integrity|writing|publishing)|\blearning (?:outcomes|environments?|experience)|\bclassrooms?\b|\bacademi(?:a|cs)\b|scholarly|peer review|social scien\w+|qualitative research|\bin research\b|\bresearchers\b|\bscientists\b|scientific (?:research|publishing|practice|writing)|research (?:practice|methods?|integrity|evaluation)|ai literacy|\bliteracy\b"
       r"|educaci[oó]n|educativ\w+|docen(?:te|cia)\w*|estudiant\w+|alumn\w+|universi(?:dad|tari)\w*|ense[nñ]anza|aprendizaje(?! autom)|escuela\w*|pedag[oó]gic\w+|alfabetizaci[oó]n|investigaci[oó]n (?:cient[ií]fica|social|cualitativa)|ciencias sociales|educa[cç][aã]o|professor\w*|ensino|escola\w*|aluno\w*|[eé]ducation|enseignant\w*|enseignement|[eé]tudiant\w*|\b[eé]coles?\b|hochschul\w*|bildung\w*|sch[uü]ler\w*|studierende\w*|lehr(?:er|kr[aä]ft)\w*|istruzione|studenti|insegnant\w+|scuol\w+|professorat|alumnat",
    6: r"\bhealth(?:care)?\b|\bmedical\b|\bmedicine\b|\bclinic\w+|\bpatients?\b|\bnurs(?:es?|ing)\b|\bhospitals?\b|mental health|well-?being|\bcare(?:givers?|giving| work| workers| homes?)\b|\bpsychotherap\w+|\btherap(?:y|ists?)\b|\bdiagnos\w+|public health|\bloneliness\b|\bsuicid\w+"
       r"|\bsalud\b|sanitari\w+|cl[ií]nic\w+|\bpacientes?\b|enfermer[ií]a|hospital\w*|cuidados\b|bienestar (?:emocional|psicol|digital)|\bsa[uú]de\b|cl[ií]nic\w+|enfermagem|\bsant[eé]\b|m[eé]dica\w+|soins\b|patient\w*|gesundheit\w*|pflege\w*|\bsalute\b|sanit[aà]\b",
    7: r"\bgender\w*|\bwomen\b|\bwoman\b|\bfeminis\w+|\bsexis\w+|\bqueer\b|\blgbt\w*|intersectional\w*|\brac(?:e|ial|ism|ialized)\b|\bethnic\w*|\bdisabilit\w+|\bdisabled\b|\bchild(?:ren|hood)?\b|\badolescen\w+|\byouth\b|\byoung (?:people|adults)|older (?:adults|people|persons|workers)|\bag(?:e)?ing\b|\bparents?\b|\bteen(?:s|agers?)?\b|\bgirls\b|indigenous"
       r"|\bg[eé]nero\b|\bmujeres\b|feminis\w+|interseccional\w*|\binfancia\b|\bni[nñ][oa]s\b|\badolescen\w+|\bj[oó]venes\b|\bjuventud\b|personas mayores|discapacidad\w*|\bdiversidad (?:sexual|funcional)|\bmulheres\b|crian[cç]as|\bjovens\b|\bidosos?\b|defici[eê]ncia|\bfemmes\b|\bgenre\b|\benfants?\b|\bjeunes\b|personnes [aâ]g[eé]es|handicap\w*|\bfrauen\b|geschlecht\w*|\bkinder\b|jugendlich\w*|\bdonne\b|\bbambin\w+|\bgiovani\b|\bdones\b|\binfants\b|indígenas?",
    8: r"environmental (?:impact|justice|sustainab\w+|footprint|cost|harm)|\bcarbon\b|energy (?:consumption|use|demand|transition)|\belectricity\b|water (?:use|consumption|footprint|stress)|\bclimate\b|\bdata cent(?:er|re)s?\b|sustainab(?:le|ility)|e-waste|\becolog\w+|\bemissions?\b|critical minerals|extractiv\w+|\bplanetary\b"
       r"|impacto ambiental|\bsostenib\w+|\bclim[aá]tic\w+|centros de datos|consumo (?:energ[eé]tico|el[eé]ctrico|de agua)|huella (?:de carbono|h[ií]drica|ecol)|medio ambiente|ecolog\w+|sustentab\w+|centros de dados|impacto? ambiental|durabilit[eé]|empreinte (?:carbone|environ\w+)|centres de donn[eé]es|nachhaltig\w+|rechenzentr\w+|\bklima\w*|sostenibilit[aà]",
    9: r"\bcopyright\w*|intellectual property|\bauthor(?:ship|s' rights)\b|\bartists?\b|\bartistic\b|\bmusic(?:ians?|al)?\b|\bfilm(?:s|making)?\b|creativ(?:e|ity)\b|cultural (?:heritage|industr\w+|production|sector|policy)|\bmuseums?\b|\bliterary\b|\bpublish(?:ers|ing industry)\b|\btranslators?\b|\baesthetic\w*|\bcinema\b|\bdesigners?\b|visual arts?"
       r"|derechos? de autor|propiedad intelectual|\bartistas?\b|\bart[ií]stic\w+|creativ(?:idad|as?|os?)\b|patrimonio cultural|industrias? cultural\w*|\bmuseos?\b|\bm[uú]sica\b|\bcine\b|direitos? autora\w+|propriedade intelectual|criativ\w+|droits? d.auteur|propri[eé]t[eé] intellectuelle|cr[eé]ati(?:on|vit[eé]|fs?|ves?)\b|\bartistes?\b|urheberrecht\w*|k[uü]nstler\w*|kreativ\w*|diritto d.autore|creativit[aà]",
    10: r"public (?:administration|sector|services?|procurement|policy|authorit\w+|managers?|employees|servants)|\bgovernment(?:s|al)?\b|welfare (?:state|system|benefits?|services)|social (?:services|security|work(?:ers?)?|protection|policy|benefits?)|bureaucra\w+|e-government|digital government|\bmunicipal\w*|street-level|\btax(?:ation| authorit\w+)?\b|civil serv\w+|local authorit\w+|emergency (?:management|services)"
        r"|administraci(?:[oó]n|ones) p[uú]blicas?|sector p[uú]blico|servicios p[uú]blicos|pol[ií]ticas p[uú]blicas|contrataci[oó]n p[uú]blica|servicios sociales|seguridad social|trabajo social|estado de bienestar|\bmunicip\w+|gobierno (?:digital|electr[oó]nico|abierto|local)|administra[cç][aã]o p[uú]blica|setor p[uú]blico|servi[cç]os p[uú]blicos|administration publique|service public|services publics|secteur public|[oö]ffentliche[nr]? (?:verwaltung|dienst)|verwaltung\w*|beh[oö]rden|pubblica amministrazione|administraci[oó] p[uú]blica",
    11: r"public (?:opinion|attitudes?|perceptions?|trust|understanding|acceptance|concern)|\battitudes? toward\w*|trust in (?:ai|artificial|algorithm\w*|technolog\w*|chatbots?|automat\w*)|perceptions? of (?:ai|artificial|algorithm\w*|generative)|representative survey|national survey|\bcitizens?\b|\beveryday (?:life|use|practices)|ai companions?|parasocial|\bhuman-ai (?:relationship|companionship|intimacy)|\bconsumers?\b|\bhouseholds?\b|\bsocial media\b|\bimaginar(?:y|ies)\b|\brespondents\b|\bpolls?\b|\badults\b"
        r"|opini[oó]n p[uú]blica|percepci[oó]n (?:social|ciudadana|p[uú]blica)|percepci(?:[oó]n|ones) (?:de|sobre)|actitudes|ciudadan\w+|vida cotidiana|confianza (?:en|hacia)|redes sociales|imaginarios?|\bhogares\b|encuestad\w+|opini[aã]o p[uú]blica|percep[cç][aã]o|confian[cç]a|cidad[aã]\w*|redes sociais|opinion publique|r[eé]seaux sociaux|citoyen\w*|\bmenages\b|[oö]ffentliche meinung|vertrauen\b|b[uü]rger\w*|opinione pubblica|cittadin\w+",
    12: r"\bgovernance\b|\bregulat\w+|\bai act\b|\blegislat\w+|geopoliti\w+|\bsovereign\w*|\bstandards?(?:i[sz]ation)?\b|\bcompliance\b|accountab\w+|\bethics? (?:guidelines|framework|principles|committee)|\bai ethics\b|\bethical (?:governance|framework|principles)|international (?:law|cooperation|relations|organi[sz]ations)|export controls?|\bmilitary\b|\bwarfare\b|\bweapons?\b|\bpolicy ?makers?\b|policy framework|responsible ai|trustworthy ai|\btransparency\b"
        r"|gobernanza|regulaci[oó]n|\bregulatori\w+|\bregular\b|reglamento\b|legislaci[oó]n|\bley(?:es)?\b|geopol[ií]tic\w+|soberan[ií]a|rendici[oó]n de cuentas|transparencia|marco (?:normativo|[eé]tico|legal)|[eé]tica de la|principios [eé]ticos|governan[cç]a|regulamenta[cç][aã]o|regula[cç][aã]o|soberania|\blei\b|gouvernance|r[eé]gulation|r[eé]glement\w*|souverainet[eé]|\bloi\b|\bregulierung\w*|\bki-verordnung|gesetz\w*|geopolitik|souver[aä]nit[aä]t|regolament\w+|governance|sovranit[aà]|governan[cç]a|regulaci[oó]",
}
AMBITOS = {n: re.compile(p, I) for n, p in A.items()}
# En el título de un libro que no está en inglés cuentan además palabras que en un resumen serían ambiguas («este trabajo», «ce travail», «diese Arbeit»)
TITULO = {n: re.compile(p, I) for n, p in {
    1: r"\btrabajo\b|\btrabalho\b|\btravail\b|\blavoro\b|\barbeit\w*|\btreball\b|\bberuf\w*|\bprofes(?:i[oó]n|s[aã]o)\w*|\bprofession\w*",
    2: r"\bpoder\b|\bpouvoirs?\b|\bpotere\b|\bmacht\b|ungerecht\w*|\bcapital\b|\bkapitalis\w+|\bexplota\w+",
    3: r"\bpol[ií]tic[aeo]s?\b|\bpolitik\b|\bpolitiques?\b|\bmedien\b|\b[oö]ffentlichkeit\w*|\binformazione\b|\bpropagand\w*|\bwahl(?:en|kampf)\b|\bfaschis\w+|\bfascis\w+",
    4: r"\bderechos?\b|\bdireitos?\b|\bdroits?\b|\bdret(?:s)?\b|\bjuges?\b|\brichter\w*|gerechtigkeit\w*|\bjustice\b|\bgiustizi\w+|\bresponsabil\w+|\bhaftung\w*|\bstrafrecht\w*|\bjuristi\w+|\bregulierung\w*",
    5: r"\beducazion\w+|\bdidattic\w+|\buniversit\w+|\bschul\w*|\bschulen\b|\b(?:hochschul)?lehre\b|\bforsch\w*|\bwissenschaft\w*|\brecerca\b|\bricerca\b|\brecherche\b|\bp[aä]dagog\w*|\bp[eé]dagog\w*",
    6: r"\bmedi[zc]in\w*|\bm[eé]decine\b|\bsalut\b|\bsanit\w+|\bcura\b|\bpsicolog\w+|\bpsycholog\w+|\bpsichiatr\w+|\bpsychotherap\w+",
    7: r"\bfeministi\w+|\bminori\b|\binfanzia\b|\bni[nñ]ez\b|\bkindheit\b|\bjugend\b|\balter(?:n|sbilder)?\b|\bvieill\w+|\bbehinderung\w*|\bteilhabe\w*|\bdisabilit\w+|\bqueere?\b",
    8: r"\bambiental\w*|\bambiente\b|\bumwelt\w*|\b[oö]kologi\w*|\b[eé]cologi\w+|\benvironnement\w*|\banthropoz[aä]n\w*|\bantropocen\w*|\banthropoc[eè]ne\b|\bclima\b|\bclimat\b",
    9: r"\barte?s?\b|\bkunst\b|\bk[uü]nste\b|\bcultur\w*|\bkultur\w*|\blitera\w+|\bcin[eé]ma\b|\bmusi[kq]\w*|\best[eé]tic\w+|\b[aä]stheti\w+|\besth[eé]ti\w+",
    10: r"\bestado\b|\b[eé]tat\b|\bstaat\w*|\bstato\b|\bestat\b|\badministra\w+|\bamministra\w+|\btribut\w+|\bsteuer(?:recht\w*)?\b|\bkommun(?:e|en|al\w*)\b",
    11: r"\balltag\w*|\bquotidian\w+|\bquotidien\w*|\bcotidian\w+|\bbeziehung\w*|\brelazion\w+|\bamor\b|\bamour\b|\bliebe\b|\bfreundschaft\w*|\bemo[zc]i\w+|\bemotion\w*|\bgef[uü]hl\w*",
    12: r"\bkrieg\w*|\bguerr\w+|\bmilit\w+|\bethi(?:k|sch\w*)\b|\b[eé]tic[aeo]s?\b|\b[eé]thiques?\b|\bgobern\w+|\bgoverna\w+|\bgouvern\w+|\bregola\w+|\br[eé]gul\w+",
}.items()}
# Un libro que habla de la sociedad en general, sin ninguno de los doce ámbitos a la vista, entra sin ámbito y lo dice
SOCIAL = re.compile(r"\bsociolog\w+|\bsoci(?:edad|edade|edades|[eé]t[eé]s?|et[aà]|etat)\b|\bsocia(?:l|les|is|le|li|ux)\b|soziolog\w+|gesellschaft\w*|\bsozial\w*|\bhumanit\w+|\buman[aeoi]\b|\bhuman[ao]s?\b|\bhumains?\b|menschsein|\bmenschlich\w*|menschheit|\bfilos[oó]f\w+|philosoph\w+|antropolog\w+|anthropolog\w+", I)
# Solo para informes, encuestas y datos: la adopción por empresas cuenta como economía política
ECONOMIA = re.compile(r"\beconom(?:y|ies|ic|ics|ía|ico|ica)\b|\bproductivi(?:ty|dad|dade)\b|\bfirms?\b|\bbusiness(?:es)?\b|\benterprises?\b|\bempresas?\b|\bstart-?ups?\b|\binvestment\b|\bentreprises?\b", I)
# «Law», «education» o «health» solos dicen poco: pesan menos que las palabras propias de cada ámbito
TECNICO = re.compile(r"deep learning[- ]based|neural networks?|convolutional|transformer[- ]based|segmentation|federated learning|reinforcement learning|benchmark(?:s|ing)?\b|state-of-the-art|classifier|feature extraction|\bIoT\b|edge computing|\bUAVs?\b|wireless|robotic arm|crop|leaf|soil|tumou?r|MRI\b|CT scans?|radiomics|genom|protein|catalyst|battery|concrete|seismic|photovoltaic|smart grid|fault diagnosis|anomaly detection|intrusion detection|object detection|image classification|time series forecasting|prediction model|random forest|XGBoost|redes neuronales|clasificador|predicci[oó]n (?:de|del) (?:precio|demanda|rendimiento)", I)


def ambitos(titulo, resumen, clave='', economia=False, libro=False, minimo=2):
    """Hasta tres ámbitos, con el peso de cada uno. El título cuenta triple. «libro» añade las palabras de TITULO."""
    r = []
    for n, er in AMBITOS.items():
        t, a = len(er.findall(titulo)), len(er.findall(resumen)) + len(er.findall(clave))
        if libro and not t:
            t = len(TITULO[n].findall(titulo))
        p = 3 * min(t, 2) + min(a, 5)
        if p >= minimo:
            r.append((n, p))
    if economia and 2 not in [n for n, _ in r]:
        p = 3 * min(len(ECONOMIA.findall(titulo)), 2) + min(len(ECONOMIA.findall(resumen)), 4)
        if p >= 3:
            r.append((2, p))
    r.sort(key=lambda x: (-x[1], x[0]))
    tope = r[0][1] if r else 0
    return [x for x in r[:3] if x[1] >= max(minimo, tope * .34)]


# ---------- 3. ¿Dónde? ----------
ESCALAS = [
    ('espana', re.compile(r"\bspain\b|\bespa[nñ]a\b|\bespanya\b|\bespanha\b|\bespagne\b|\bspanien\b|\bspagna\b|\bspaniards\b|\bspanish (?!language|version|translation|speaking|and english)|\b(?:universidad|sociedad|poblaci[oó]n|econom[ií]a|administraci[oó]n|empresa|legislaci[oó]n|constituci[oó]n|derecho|ordenamiento|sistema)\w* (?:\w+ )?espa[nñ]ol\w*|\bAndaluc[ií]a\b|\bCatalu(?:ny|ñ)a\b|\bCatalonia\b|\bEuskadi\b|\bPa[ií]s Vasco\b|\bGalicia\b|\bComunitat Valenciana\b|\bMadrid\b|\bBarcelona\b", I)),
    ('ue', re.compile(r"\beuropean union\b|\beurope(?:an)?\b|\bEU\b|\bUE\b|uni[oó]n europea|uni[aã]o europeia|union europ[eé]enne|\beuropa\b|\beurop[eé]\w*|\bai act\b|reglamento (?:\w+ )?(?:europeo|de inteligencia)|\bgdpr\b|\brgpd\b|\bunited kingdom\b|\bUK\b|\bbritain\b|\bbritish\b|\bengland\b|\bscotland\b|\bireland\b|\bfrance\b|\bfrench\b|\bfrancia\b|\bgerman(?:y|s)?\b|\bdeutsch\w*|\balemania\b|\bital(?:y|ian|ia)\b|\bportugal\b|\bnetherlands\b|\bdutch\b|\bbelgi(?:um|an)\b|\bsw(?:eden|edish)\b|\bnorw(?:ay|egian)\b|\bdenmark\b|\bdanish\b|\bfin(?:land|nish)\b|\bpoland\b|\bpolish\b|\bczech\b|\bslovak\w*|\bhungar\w+|\bromania\w*|\bbulgaria\w*|\bgree(?:ce|k)\b|\baustria\w*|\bswitzerland\b|\bswiss\b|\bcroatia\w*|\bserbia\w*|\bukrain\w+|\blithuania\w*|\blatvia\w*|\bestonia\w*|\bsloveni\w+", I)),
    ('latam', re.compile(r"\blatin america\w*|am[eé]rica latina|latinoam[eé]rica\w*|iberoam[eé]rica\w*|\bcaribbean\b|\bcaribe\b|\bm[eé]xic\w+|\bmexican\w*|\bbra[sz]il\w*|\bargentin\w+|\bchile\w*|\bcolombia\w*|\bper[uú]\b|\bperuan\w+|\becuador\w*|\becuatorian\w+|\bbolivia\w*|\buruguay\w*|\bparaguay\w*|\bvenez\w+|\bcuba\w*|\bcosta rica\w*|\bpanam[aá]\w*|\bguatemal\w+|\bhondur\w+|\bnicarag\w+|\bdominican\w*", I)),
    ('eeuu', re.compile(r"\bunited states\b|\bU\.?S\.?A?\b(?! dollars?)|\bamericans?\b|\bestados unidos\b|\b[eé]tats-unis\b|\bcalifornia\b|\bnew york\b|\btexas\b|\bfederal (?:agencies|government|register)\b", re.S)),
]
OTROS = [('China', r"\bchin(?:a|ese)\b"), ('India', r"\bindia\w*"), ('Japón', r"\bjapan\w*|\bjap[oó]n"), ('Corea del Sur', r"\bkorea\w*|\bcorea\b"), ('Australia', r"\baustralia\w*"), ('Canadá', r"\bcanad\w+"), ('Turquía', r"\bturk(?:ey|ish|iye)\b|\bturqu[ií]a"),
         ('Indonesia', r"\bindonesia\w*"), ('Vietnam', r"\bviet ?nam\w*"), ('Malasia', r"\bmalaysia\w*"), ('Filipinas', r"\bphilippin\w+|\bfilipin\w+"), ('Tailandia', r"\bthai(?:land)?\b"), ('Pakistán', r"\bpakistan\w*"), ('Bangladés', r"\bbangladesh\w*"),
         ('Arabia Saudí', r"\bsaudi\b"), ('Emiratos', r"\bemirat\w+|\bUAE\b"), ('Israel', r"\bisrael\w*"), ('Palestina', r"\bpalestin\w+|\bgaza\b"), ('Irán', r"\biran\w*"), ('Egipto', r"\begypt\w*"), ('Marruecos', r"\bmorocc\w+|\bmarruecos|\bmaroc\b"), ('Nigeria', r"\bnigeria\w*"),
         ('Kenia', r"\bkenya\w*"), ('Ghana', r"\bghana\w*"), ('Sudáfrica', r"\bsouth africa\w*|\bsud[aá]frica"), ('Etiopía', r"\bethiopia\w*"), ('África', r"\bafrica\w*|\b[aá]frica\b|\bafrique"), ('Rusia', r"\brussia\w*|\brusia"), ('Taiwán', r"\btaiwan\w*"), ('Hong Kong', r"\bhong kong\b"), ('Singapur', r"\bsingapor\w*"), ('Nueva Zelanda', r"\bnew zealand\b"), ('Asia', r"\bsoutheast asia\w*|\bsouth asia\w*|\bASEAN\b"), ('Oriente Medio', r"\bmiddle east\w*|\bMENA\b")]
OTROS = [(n, re.compile(p, I)) for n, p in OTROS]
MUNDIAL = re.compile(r"\bcross-(?:national|country)\b|\bworldwide\b|\bglobal(?:ly)? (?:survey|governance|evidence|analysis|comparison|index)|\b\d{2,3} countries\b|\b\d{2,3} pa[ií]ses\b|\bunited nations\b|naciones unidas|\bunesco\b|\bglobal south\b", I)


def escala(titulo, resumen):
    """Escala territorial propuesta: gana la del título; si no, la que más se repite. Vacía si no hay pistas."""
    for texto, minimo in ((titulo, 1), (resumen, 2), (resumen, 1)):
        v = [(len(er.findall(texto)), e, '') for e, er in ESCALAS] + [(len(er.findall(texto)), 'otro', n) for n, er in OTROS]
        if MUNDIAL.search(texto):
            v.append((len(MUNDIAL.findall(texto)) + 1, 'mundial', ''))
        v = [x for x in v if x[0] >= minimo]
        if v:
            v.sort(key=lambda x: -x[0])
            return v[0][1], v[0][2]
    return '', ''


# ---------- 4. ¿En qué lengua? ----------
LENGUAS = {
    'es': 'el la los las del al un una que por con para se su sus es son como más este esta entre sobre desde y en de lo inteligencia algoritmos',
    'en': 'the of and to in is for on with that by as are this from an at be which these its we our how',
    'pt': 'o os as do da dos das no na nos nas um uma que por com para se seu sua são como mais este esta entre sobre e em de ao à não pela pelo inteligência algoritmos',
    'fr': 'le la les des du au aux un une que qui par avec pour se sa son ses est sont comme plus ce cette entre sur et en de dans ne pas l d qu n ou artificielle algorithme algorithmes',
    'it': 'il lo la i gli le del della dei delle al alla un una che per con si suo sua è sono come più questo questa tra sul e in di nel nella non che senza nell dell all sull dall agli dalla dalle nelle sulla sulle allo dello l d intelligenza artificiale algoritmi',
    'de': 'der die das den dem des ein eine einer und zu von mit für auf ist sind im als auch wie nicht sich bei durch aus werden zur zum künstliche künstlicher künstlichen algorithmen algorithmus',
    'ca': "el la els les del dels al als un una que per amb es és són com més aquest aquesta entre sobre i en de l d no pel pels seva seu intel·ligència algorisme algorismes",
}
# Lenguas que el observatorio no recoge: se reconocen para no confundirlas con las admitidas
OTRAS = {'id': 'yang dan dengan untuk dalam pada ini dari di adalah sebagai tidak', 'tr': 've bir bu için ile olarak da de bu çok daha', 'pl': 'w i na z do się jest oraz nie że od przez', 'nl': 'het een van voor met zijn op te dat niet en de is in',
         'ro': 'și în la cu pentru este din care prin sunt mai', 'sv': 'och att det som på för med är av den ett', 'da': 'og at det som på for med er af den et til', 'hu': 'és hogy nem egy ez vagy az', 'cs': 'a je na se že pro jsou nebo z v', 'hr': 'i je u na se da za su od koji', 'fi': 'ja on ei että se ovat', 'vi': 'và của các trong là cho được', 'uz': 'va bilan uchun bu'}
LENGUAS.update({'x-' + k: v for k, v in OTRAS.items()})
LENGUAS = {k: set(v.split()) for k, v in LENGUAS.items()}
PROPIAS = {'es': r'ñ|¿|¡|ción\b|ciones\b|dad\b', 'pt': r'ção\b|ções\b|ã|õ|lh|nh|dade\b', 'fr': r"\b[ldnqs]['’]|œ|é\b|eux\b|ique\b|ê", 'it': r"zione\b|zioni\b|\b[ld]ell|ità\b|gli\b|\b(?:all|nell|sull|dall|quell)['’]|\b\w{3,}enza\b", 'de': r'ß|ä|ö|ü|ung\b|keit\b', 'ca': r"l·l|\bamb\b|ció\b|cions\b|\b[ld]['’]", 'en': r'\bthe\b|tion\b|ing\b'}


def lengua(texto, declarada=''):
    """Lengua de un texto. La que declara la fuente solo decide cuando el texto deja dudas: a menudo está mal puesta."""
    t = limpiar(texto).lower()
    if not t:
        return ''
    raros = len(re.findall(r'[\u0370-\u1cff\u2c80-\u2dff\u3040-\u9fff\uac00-\ud7af]', t))
    if raros > len(t) * .15:
        return 'otra'
    w = re.findall(r"[a-zà-ÿœ·]+", t)
    if not w:
        return ''
    v = {k: sum(x in s for x in w) / len(w) + (.12 * min(3, len(re.findall(PROPIAS[k], t))) / 3 if k in PROPIAS else 0) for k, s in LENGUAS.items()}
    k = max(v, key=v.get)
    if declarada in v and v[k] - v[declarada] < .08:
        k = declarada
    if v[k] < .1:
        return ''  # demasiado breve para saberlo: decide la fuente
    return 'otra' if k.startswith('x-') else k


ADMITIDAS = {'es', 'en', 'pt', 'fr', 'it', 'de', 'ca', 'gl', 'eu'}
ENCUESTA = re.compile(r"\bsurvey(?:s|ed)?\b|\bquestionnaires?\b|\brespondents\b|\bpoll(?:s|ing)?\b|\bencuesta\w*|\bcuestionario\w*|\bquestion[aá]rio\w*|\benqu[eê]te\w*|\bsondage\w*|\bumfrage\w*|\bbefrag\w+|\bsondaggi\w*|\benquesta\w*", I)
