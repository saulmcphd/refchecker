"""Candidate real references for the psychology benchmark.

These are typed in from the author's knowledge of the literature and are NOT
ground truth until ``verify_candidates.py`` has checked each one against an
independent registry (the DOI registry via doi.org/Crossref for works with a
DOI; the Library of Congress catalogue, falling back to Open Library, for
books and chapters without one). Rows that fail verification are written to
the benchmark with ``label_status = unsure`` and excluded from scoring.

Fields: id, category, authors (list "Surname, Initials"), year, title,
container (journal / book title for chapters / publisher for books),
volume, issue, pages, doi, publisher, editors, language.
"""

R = []


def art(i, authors, year, title, journal, vol, iss, pages, doi, cat="article", lang="en"):
    R.append(dict(id=i, category=cat, type="article", authors=authors, year=year,
                  title=title, container=journal, volume=vol, issue=iss, pages=pages,
                  doi=doi, publisher="", editors=[], language=lang))


def book(i, authors, year, title, publisher, doi="", cat="book", lang="en", edition=""):
    R.append(dict(id=i, category=cat, type="book", authors=authors, year=year,
                  title=title, container="", volume="", issue="", pages="",
                  doi=doi, publisher=publisher, editors=[], language=lang, edition=edition))


def chap(i, authors, year, title, booktitle, editors, pages, publisher, doi="", vol="", cat="chapter", lang="en"):
    R.append(dict(id=i, category=cat, type="chapter", authors=authors, year=year,
                  title=title, container=booktitle, volume=vol, issue="", pages=pages,
                  doi=doi, publisher=publisher, editors=editors, language=lang))


# --- Classic journal articles (pre-1980) -----------------------------------
C = "classic_article"
art("R001", ["Milgram, S."], 1963, "Behavioral study of obedience", "Journal of Abnormal and Social Psychology", "67", "4", "371-378", "10.1037/h0040525", C)
art("R002", ["Asch, S. E."], 1956, "Studies of independence and conformity: I. A minority of one against a unanimous majority", "Psychological Monographs: General and Applied", "70", "9", "1-70", "10.1037/h0093718", C)
art("R003", ["Festinger, L.", "Carlsmith, J. M."], 1959, "Cognitive consequences of forced compliance", "Journal of Abnormal and Social Psychology", "58", "2", "203-210", "10.1037/h0041593", C)
art("R004", ["Miller, G. A."], 1956, "The magical number seven, plus or minus two: Some limits on our capacity for processing information", "Psychological Review", "63", "2", "81-97", "10.1037/h0043158", C)
art("R005", ["Tversky, A.", "Kahneman, D."], 1974, "Judgment under uncertainty: Heuristics and biases", "Science", "185", "4157", "1124-1131", "10.1126/science.185.4157.1124", C)
art("R006", ["Harlow, H. F."], 1958, "The nature of love", "American Psychologist", "13", "12", "673-685", "10.1037/h0047884", C)
art("R007", ["Rosenhan, D. L."], 1973, "On being sane in insane places", "Science", "179", "4070", "250-258", "10.1126/science.179.4070.250", C)
art("R008", ["Bandura, A.", "Ross, D.", "Ross, S. A."], 1961, "Transmission of aggression through imitation of aggressive models", "Journal of Abnormal and Social Psychology", "63", "3", "575-582", "10.1037/h0045925", C)
art("R009", ["Rotter, J. B."], 1966, "Generalized expectancies for internal versus external control of reinforcement", "Psychological Monographs: General and Applied", "80", "1", "1-28", "10.1037/h0092976", C)
art("R010", ["Ainsworth, M. D. S.", "Bell, S. M."], 1970, "Attachment, exploration, and separation: Illustrated by the behavior of one-year-olds in a strange situation", "Child Development", "41", "1", "49-67", "10.2307/1127388", C)
art("R011", ["Loftus, E. F.", "Palmer, J. C."], 1974, "Reconstruction of automobile destruction: An example of the interaction between language and memory", "Journal of Verbal Learning and Verbal Behavior", "13", "5", "585-589", "10.1016/S0022-5371(74)80011-3", C)
art("R012", ["Peterson, L.", "Peterson, M. J."], 1959, "Short-term retention of individual verbal items", "Journal of Experimental Psychology", "58", "3", "193-198", "10.1037/h0049234", C)
art("R013", ["Craik, F. I. M.", "Lockhart, R. S."], 1972, "Levels of processing: A framework for memory research", "Journal of Verbal Learning and Verbal Behavior", "11", "6", "671-684", "10.1016/S0022-5371(72)80001-X", C)
art("R014", ["Seligman, M. E. P.", "Maier, S. F."], 1967, "Failure to escape traumatic shock", "Journal of Experimental Psychology", "74", "1", "1-9", "10.1037/h0024514", C)
art("R015", ["Watson, J. B.", "Rayner, R."], 1920, "Conditioned emotional reactions", "Journal of Experimental Psychology", "3", "1", "1-14", "10.1037/h0069608", C)
art("R016", ["Holmes, T. H.", "Rahe, R. H."], 1967, "The social readjustment rating scale", "Journal of Psychosomatic Research", "11", "2", "213-218", "10.1016/0022-3999(67)90010-4", C)
art("R017", ["Darley, J. M.", "Latane, B."], 1968, "Bystander intervention in emergencies: Diffusion of responsibility", "Journal of Personality and Social Psychology", "8", "4", "377-383", "10.1037/h0025589", C)
art("R018", ["Tajfel, H."], 1970, "Experiments in intergroup discrimination", "Scientific American", "223", "5", "96-102", "10.1038/scientificamerican1170-96", C)
art("R019", ["Stroop, J. R."], 1935, "Studies of interference in serial verbal reactions", "Journal of Experimental Psychology", "18", "6", "643-662", "10.1037/h0054651", C)
art("R020", ["Nisbett, R. E.", "Wilson, T. D."], 1977, "Telling more than we can know: Verbal reports on mental processes", "Psychological Review", "84", "3", "231-259", "10.1037/0033-295X.84.3.231", C)
art("R021", ["Schachter, S.", "Singer, J."], 1962, "Cognitive, social, and physiological determinants of emotional state", "Psychological Review", "69", "5", "379-399", "10.1037/h0046234", C)
art("R022", ["Zajonc, R. B."], 1968, "Attitudinal effects of mere exposure", "Journal of Personality and Social Psychology", "9", "2", "1-27", "10.1037/h0025848", C)
art("R023", ["Bem, S. L."], 1974, "The measurement of psychological androgyny", "Journal of Consulting and Clinical Psychology", "42", "2", "155-162", "10.1037/h0036215", C)
art("R024", ["Beck, A. T.", "Ward, C. H.", "Mendelson, M.", "Mock, J.", "Erbaugh, J."], 1961, "An inventory for measuring depression", "Archives of General Psychiatry", "4", "6", "561-571", "10.1001/archpsyc.1961.01710120031004", C)
art("R025", ["Shiffrin, R. M.", "Schneider, W."], 1977, "Controlled and automatic human information processing: II. Perceptual learning, automatic attending and a general theory", "Psychological Review", "84", "2", "127-190", "10.1037/0033-295X.84.2.127", C)
art("R026", ["Sperling, G."], 1960, "The information available in brief visual presentations", "Psychological Monographs: General and Applied", "74", "11", "1-29", "10.1037/h0093759", C)
art("R027", ["Godden, D. R.", "Baddeley, A. D."], 1975, "Context-dependent memory in two natural environments: On land and underwater", "British Journal of Psychology", "66", "3", "325-331", "10.1111/j.2044-8295.1975.tb01468.x", C)
art("R028", ["Tulving, E.", "Thomson, D. M."], 1973, "Encoding specificity and retrieval processes in episodic memory", "Psychological Review", "80", "5", "352-373", "10.1037/h0020071", C)
art("R029", ["Gibson, E. J.", "Walk, R. D."], 1960, "The \"visual cliff\"", "Scientific American", "202", "4", "64-71", "10.1038/scientificamerican0460-64", C)
art("R030", ["Garcia, J.", "Koelling, R. A."], 1966, "Relation of cue to consequence in avoidance learning", "Psychonomic Science", "4", "3", "123-124", "10.3758/BF03342209", C)
art("R031", ["Tolman, E. C."], 1948, "Cognitive maps in rats and men", "Psychological Review", "55", "4", "189-208", "10.1037/h0061626", C)
art("R032", ["Sternberg, S."], 1966, "High-speed scanning in human memory", "Science", "153", "3736", "652-654", "10.1126/science.153.3736.652", C)
art("R033", ["Bandura, A."], 1977, "Self-efficacy: Toward a unifying theory of behavioral change", "Psychological Review", "84", "2", "191-215", "10.1037/0033-295X.84.2.191", C)
art("R034", ["Flavell, J. H."], 1979, "Metacognition and cognitive monitoring: A new area of cognitive-developmental inquiry", "American Psychologist", "34", "10", "906-911", "10.1037/0003-066X.34.10.906", C)
art("R035", ["Kahneman, D.", "Tversky, A."], 1979, "Prospect theory: An analysis of decision under risk", "Econometrica", "47", "2", "263-291", "10.2307/1914185", C)

# --- Modern journal articles -------------------------------------------------
A = "article"
art("R036", ["Ryan, R. M.", "Deci, E. L."], 2000, "Self-determination theory and the facilitation of intrinsic motivation, social development, and well-being", "American Psychologist", "55", "1", "68-78", "10.1037/0003-066X.55.1.68")
art("R037", ["Baron, R. M.", "Kenny, D. A."], 1986, "The moderator-mediator variable distinction in social psychological research: Conceptual, strategic, and statistical considerations", "Journal of Personality and Social Psychology", "51", "6", "1173-1182", "10.1037/0022-3514.51.6.1173")
art("R038", ["Braun, V.", "Clarke, V."], 2006, "Using thematic analysis in psychology", "Qualitative Research in Psychology", "3", "2", "77-101", "10.1191/1478088706qp063oa")
art("R039", ["Open Science Collaboration"], 2015, "Estimating the reproducibility of psychological science", "Science", "349", "6251", "aac4716", "10.1126/science.aac4716")
art("R040", ["Simmons, J. P.", "Nelson, L. D.", "Simonsohn, U."], 2011, "False-positive psychology: Undisclosed flexibility in data collection and analysis allows presenting anything as significant", "Psychological Science", "22", "11", "1359-1366", "10.1177/0956797611417632")
art("R041", ["Cohen, J."], 1992, "A power primer", "Psychological Bulletin", "112", "1", "155-159", "10.1037/0033-2909.112.1.155")
art("R042", ["Hu, L.", "Bentler, P. M."], 1999, "Cutoff criteria for fit indexes in covariance structure analysis: Conventional criteria versus new alternatives", "Structural Equation Modeling: A Multidisciplinary Journal", "6", "1", "1-55", "10.1080/10705519909540118")
art("R043", ["Podsakoff, P. M.", "MacKenzie, S. B.", "Lee, J.-Y.", "Podsakoff, N. P."], 2003, "Common method biases in behavioral research: A critical review of the literature and recommended remedies", "Journal of Applied Psychology", "88", "5", "879-903", "10.1037/0021-9010.88.5.879")
art("R044", ["Ajzen, I."], 1991, "The theory of planned behavior", "Organizational Behavior and Human Decision Processes", "50", "2", "179-211", "10.1016/0749-5978(91)90020-T")
art("R045", ["Kroenke, K.", "Spitzer, R. L.", "Williams, J. B. W."], 2001, "The PHQ-9: Validity of a brief depression severity measure", "Journal of General Internal Medicine", "16", "9", "606-613", "10.1046/j.1525-1497.2001.016009606.x")
art("R046", ["Spitzer, R. L.", "Kroenke, K.", "Williams, J. B. W.", "Lowe, B."], 2006, "A brief measure for assessing generalized anxiety disorder: The GAD-7", "Archives of Internal Medicine", "166", "10", "1092-1097", "10.1001/archinte.166.10.1092")
art("R047", ["Cohen, S.", "Kamarck, T.", "Mermelstein, R."], 1983, "A global measure of perceived stress", "Journal of Health and Social Behavior", "24", "4", "385-396", "10.2307/2136404")
art("R048", ["Watson, D.", "Clark, L. A.", "Tellegen, A."], 1988, "Development and validation of brief measures of positive and negative affect: The PANAS scales", "Journal of Personality and Social Psychology", "54", "6", "1063-1070", "10.1037/0022-3514.54.6.1063")
art("R049", ["Diener, E.", "Emmons, R. A.", "Larsen, R. J.", "Griffin, S."], 1985, "The Satisfaction With Life Scale", "Journal of Personality Assessment", "49", "1", "71-75", "10.1207/s15327752jpa4901_13")
art("R050", ["Baumeister, R. F.", "Leary, M. R."], 1995, "The need to belong: Desire for interpersonal attachments as a fundamental human motivation", "Psychological Bulletin", "117", "3", "497-529", "10.1037/0033-2909.117.3.497")
art("R051", ["Markus, H. R.", "Kitayama, S."], 1991, "Culture and the self: Implications for cognition, emotion, and motivation", "Psychological Review", "98", "2", "224-253", "10.1037/0033-295X.98.2.224")
art("R052", ["Greenwald, A. G.", "McGhee, D. E.", "Schwartz, J. L. K."], 1998, "Measuring individual differences in implicit cognition: The implicit association test", "Journal of Personality and Social Psychology", "74", "6", "1464-1480", "10.1037/0022-3514.74.6.1464")
art("R053", ["Baumeister, R. F.", "Bratslavsky, E.", "Muraven, M.", "Tice, D. M."], 1998, "Ego depletion: Is the active self a limited resource?", "Journal of Personality and Social Psychology", "74", "5", "1252-1265", "10.1037/0022-3514.74.5.1252")
art("R054", ["Hagger, M. S.", "Chatzisarantis, N. L. D.", "Alberts, H.", "Anggono, C. O.", "Batailler, C.", "Birt, A. R.", "Brand, R.", "Brandt, M. J.", "Brewer, G.", "Bruyneel, S."], 2016, "A multilab preregistered replication of the ego-depletion effect", "Perspectives on Psychological Science", "11", "4", "546-573", "10.1177/1745691616652873")
art("R055", ["Steele, C. M.", "Aronson, J."], 1995, "Stereotype threat and the intellectual test performance of African Americans", "Journal of Personality and Social Psychology", "69", "5", "797-811", "10.1037/0022-3514.69.5.797")
art("R056", ["Gross, J. J."], 1998, "The emerging field of emotion regulation: An integrative review", "Review of General Psychology", "2", "3", "271-299", "10.1037/1089-2680.2.3.271")
art("R057", ["Fredrickson, B. L."], 2001, "The role of positive emotions in positive psychology: The broaden-and-build theory of positive emotions", "American Psychologist", "56", "3", "218-226", "10.1037/0003-066X.56.3.218")
art("R058", ["Seligman, M. E. P.", "Csikszentmihalyi, M."], 2000, "Positive psychology: An introduction", "American Psychologist", "55", "1", "5-14", "10.1037/0003-066X.55.1.5")
art("R059", ["Hazan, C.", "Shaver, P."], 1987, "Romantic love conceptualized as an attachment process", "Journal of Personality and Social Psychology", "52", "3", "511-524", "10.1037/0022-3514.52.3.511")
art("R060", ["Bartholomew, K.", "Horowitz, L. M."], 1991, "Attachment styles among young adults: A test of a four-category model", "Journal of Personality and Social Psychology", "61", "2", "226-244", "10.1037/0022-3514.61.2.226")
art("R061", ["Baddeley, A."], 2000, "The episodic buffer: A new component of working memory?", "Trends in Cognitive Sciences", "4", "11", "417-423", "10.1016/S1364-6613(00)01538-2")
art("R062", ["Kruger, J.", "Dunning, D."], 1999, "Unskilled and unaware of it: How difficulties in recognizing one's own incompetence lead to inflated self-assessments", "Journal of Personality and Social Psychology", "77", "6", "1121-1134", "10.1037/0022-3514.77.6.1121")
art("R063", ["Tversky, A.", "Kahneman, D."], 1981, "The framing of decisions and the psychology of choice", "Science", "211", "4481", "453-458", "10.1126/science.7455683")
art("R064", ["Mischel, W.", "Shoda, Y.", "Rodriguez, M. L."], 1989, "Delay of gratification in children", "Science", "244", "4907", "933-938", "10.1126/science.2658056")
art("R065", ["McCrae, R. R.", "Costa, P. T."], 1987, "Validation of the five-factor model of personality across instruments and observers", "Journal of Personality and Social Psychology", "52", "1", "81-90", "10.1037/0022-3514.52.1.81")
art("R066", ["Goldberg, L. R."], 1990, "An alternative \"description of personality\": The Big-Five factor structure", "Journal of Personality and Social Psychology", "59", "6", "1216-1229", "10.1037/0022-3514.59.6.1216")
art("R067", ["Felitti, V. J.", "Anda, R. F.", "Nordenberg, D.", "Williamson, D. F.", "Spitz, A. M.", "Edwards, V.", "Koss, M. P.", "Marks, J. S."], 1998, "Relationship of childhood abuse and household dysfunction to many of the leading causes of death in adults: The Adverse Childhood Experiences (ACE) Study", "American Journal of Preventive Medicine", "14", "4", "245-258", "10.1016/S0749-3797(98)00017-8")
art("R068", ["Hofmann, S. G.", "Asnaani, A.", "Vonk, I. J. J.", "Sawyer, A. T.", "Fang, A."], 2012, "The efficacy of cognitive behavioral therapy: A review of meta-analyses", "Cognitive Therapy and Research", "36", "5", "427-440", "10.1007/s10608-012-9476-1")
art("R069", ["Button, K. S.", "Ioannidis, J. P. A.", "Mokrysz, C.", "Nosek, B. A.", "Flint, J.", "Robinson, E. S. J.", "Munafo, M. R."], 2013, "Power failure: Why small sample size undermines the reliability of neuroscience", "Nature Reviews Neuroscience", "14", "5", "365-376", "10.1038/nrn3475")
art("R070", ["Henrich, J.", "Heine, S. J.", "Norenzayan, A."], 2010, "The weirdest people in the world?", "Behavioral and Brain Sciences", "33", "2-3", "61-83", "10.1017/S0140525X0999152X")
art("R071", ["Faul, F.", "Erdfelder, E.", "Lang, A.-G.", "Buchner, A."], 2007, "G*Power 3: A flexible statistical power analysis program for the social, behavioral, and biomedical sciences", "Behavior Research Methods", "39", "2", "175-191", "10.3758/BF03193146")
art("R072", ["Bem, D. J."], 2011, "Feeling the future: Experimental evidence for anomalous retroactive influences on cognition and affect", "Journal of Personality and Social Psychology", "100", "3", "407-425", "10.1037/a0021524")
art("R073", ["Duckworth, A. L.", "Peterson, C.", "Matthews, M. D.", "Kelly, D. R."], 2007, "Grit: Perseverance and passion for long-term goals", "Journal of Personality and Social Psychology", "92", "6", "1087-1101", "10.1037/0022-3514.92.6.1087")
art("R074", ["Twenge, J. M.", "Joiner, T. E.", "Rogers, M. L.", "Martin, G. N."], 2018, "Increases in depressive symptoms, suicide-related outcomes, and suicide rates among U.S. adolescents after 2010 and links to increased new media screen time", "Clinical Psychological Science", "6", "1", "3-17", "10.1177/2167702617723376")
art("R075", ["Orben, A.", "Przybylski, A. K."], 2019, "The association between adolescent well-being and digital technology use", "Nature Human Behaviour", "3", "2", "173-182", "10.1038/s41562-018-0506-1")
art("R076", ["Ioannidis, J. P. A."], 2005, "Why most published research findings are false", "PLoS Medicine", "2", "8", "e124", "10.1371/journal.pmed.0020124")
art("R077", ["Cumming, G."], 2014, "The new statistics: Why and how", "Psychological Science", "25", "1", "7-29", "10.1177/0956797613504966")
art("R078", ["Nosek, B. A.", "Ebersole, C. R.", "DeHaven, A. C.", "Mellor, D. T."], 2018, "The preregistration revolution", "Proceedings of the National Academy of Sciences", "115", "11", "2600-2606", "10.1073/pnas.1708274114")
art("R079", ["Lakens, D."], 2013, "Calculating and reporting effect sizes to facilitate cumulative science: A practical primer for t-tests and ANOVAs", "Frontiers in Psychology", "4", "", "863", "10.3389/fpsyg.2013.00863")
art("R080", ["Cialdini, R. B.", "Reno, R. R.", "Kallgren, C. A."], 1990, "A focus theory of normative conduct: Recycling the concept of norms to reduce littering in public places", "Journal of Personality and Social Psychology", "58", "6", "1015-1026", "10.1037/0022-3514.58.6.1015")
art("R081", ["Prochaska, J. O.", "DiClemente, C. C."], 1983, "Stages and processes of self-change of smoking: Toward an integrative model of change", "Journal of Consulting and Clinical Psychology", "51", "3", "390-395", "10.1037/0022-006X.51.3.390")
art("R082", ["Posner, M. I."], 1980, "Orienting of attention", "Quarterly Journal of Experimental Psychology", "32", "1", "3-25", "10.1080/00335558008248231")
art("R083", ["Baron-Cohen, S.", "Leslie, A. M.", "Frith, U."], 1985, "Does the autistic child have a \"theory of mind\"?", "Cognition", "21", "1", "37-46", "10.1016/0010-0277(85)90022-8")
art("R084", ["Wimmer, H.", "Perner, J."], 1983, "Beliefs about beliefs: Representation and constraining function of wrong beliefs in young children's understanding of deception", "Cognition", "13", "1", "103-128", "10.1016/0010-0277(83)90004-5")
art("R085", ["Gelman, A.", "Loken, E."], 2014, "The statistical crisis in science", "American Scientist", "102", "6", "460-465", "10.1511/2014.111.460")

# --- Books ---------------------------------------------------------------------
book("R086", ["Bowlby, J."], 1969, "Attachment and loss: Vol. 1. Attachment", "Basic Books")
book("R087", ["Bowlby, J."], 1988, "A secure base: Parent-child attachment and healthy human development", "Basic Books")
book("R088", ["Bandura, A."], 1977, "Social learning theory", "Prentice Hall")
book("R089", ["Bandura, A."], 1986, "Social foundations of thought and action: A social cognitive theory", "Prentice-Hall")
book("R090", ["Bandura, A."], 1997, "Self-efficacy: The exercise of control", "W. H. Freeman")
book("R091", ["Festinger, L."], 1957, "A theory of cognitive dissonance", "Stanford University Press")
book("R092", ["Piaget, J."], 1952, "The origins of intelligence in children", "International Universities Press")
book("R093", ["Vygotsky, L. S."], 1978, "Mind in society: The development of higher psychological processes", "Harvard University Press")
book("R094", ["Maslow, A. H."], 1954, "Motivation and personality", "Harper & Row")
book("R095", ["Rogers, C. R."], 1961, "On becoming a person: A therapist's view of psychotherapy", "Houghton Mifflin")
book("R096", ["Skinner, B. F."], 1953, "Science and human behavior", "Macmillan")
book("R097", ["Kahneman, D."], 2011, "Thinking, fast and slow", "Farrar, Straus and Giroux")
book("R098", ["Cohen, J."], 1988, "Statistical power analysis for the behavioral sciences", "Lawrence Erlbaum Associates", edition="2")
book("R099", ["American Psychiatric Association"], 2013, "Diagnostic and statistical manual of mental disorders", "American Psychiatric Publishing", doi="10.1176/appi.books.9780890425596", edition="5")
book("R100", ["Erikson, E. H."], 1950, "Childhood and society", "W. W. Norton")
book("R101", ["Allport, G. W."], 1954, "The nature of prejudice", "Addison-Wesley")
book("R102", ["Lazarus, R. S.", "Folkman, S."], 1984, "Stress, appraisal, and coping", "Springer")
book("R103", ["Beck, A. T.", "Rush, A. J.", "Shaw, B. F.", "Emery, G."], 1979, "Cognitive therapy of depression", "Guilford Press")
book("R104", ["Bronfenbrenner, U."], 1979, "The ecology of human development: Experiments by nature and design", "Harvard University Press")
book("R105", ["Goffman, E."], 1959, "The presentation of self in everyday life", "Doubleday")
book("R106", ["Heider, F."], 1958, "The psychology of interpersonal relations", "Wiley")
book("R107", ["Milgram, S."], 1974, "Obedience to authority: An experimental view", "Harper & Row")
book("R108", ["Seligman, M. E. P."], 1975, "Helplessness: On depression, development, and death", "W. H. Freeman")
book("R109", ["Deci, E. L.", "Ryan, R. M."], 1985, "Intrinsic motivation and self-determination in human behavior", "Plenum Press", doi="10.1007/978-1-4899-2271-7")
book("R110", ["Csikszentmihalyi, M."], 1990, "Flow: The psychology of optimal experience", "Harper & Row")
book("R111", ["Ainsworth, M. D. S.", "Blehar, M. C.", "Waters, E.", "Wall, S."], 1978, "Patterns of attachment: A psychological study of the strange situation", "Lawrence Erlbaum Associates")
book("R112", ["Gilligan, C."], 1982, "In a different voice: Psychological theory and women's development", "Harvard University Press")
book("R113", ["Neisser, U."], 1967, "Cognitive psychology", "Appleton-Century-Crofts")
book("R114", ["Shadish, W. R.", "Cook, T. D.", "Campbell, D. T."], 2002, "Experimental and quasi-experimental designs for generalized causal inference", "Houghton Mifflin")
book("R115", ["Rosenberg, M."], 1965, "Society and the adolescent self-image", "Princeton University Press")
book("R116", ["Hebb, D. O."], 1949, "The organization of behavior: A neuropsychological theory", "Wiley")
book("R117", ["Kelly, G. A."], 1955, "The psychology of personal constructs", "W. W. Norton")
book("R118", ["Baron-Cohen, S."], 1995, "Mindblindness: An essay on autism and theory of mind", "MIT Press", doi="10.7551/mitpress/4635.001.0001")
book("R119", ["Linehan, M. M."], 1993, "Cognitive-behavioral treatment of borderline personality disorder", "Guilford Press")
book("R120", ["Miller, W. R.", "Rollnick, S."], 2013, "Motivational interviewing: Helping people change", "Guilford Press", edition="3")
book("R121", ["Hayes, S. C.", "Strosahl, K. D.", "Wilson, K. G."], 1999, "Acceptance and commitment therapy: An experiential approach to behavior change", "Guilford Press")
book("R122", ["Mischel, W."], 1968, "Personality and assessment", "Wiley")
book("R123", ["American Psychological Association"], 2020, "Publication manual of the American Psychological Association", "American Psychological Association", doi="10.1037/0000165-000", edition="7")
book("R124", ["Tabachnick, B. G.", "Fidell, L. S."], 2013, "Using multivariate statistics", "Pearson", edition="6")

# --- Book chapters ---------------------------------------------------------------
chap("R125", ["Atkinson, R. C.", "Shiffrin, R. M."], 1968, "Human memory: A proposed system and its control processes", "Psychology of Learning and Motivation", ["Spence, K. W.", "Spence, J. T."], "89-195", "Academic Press", "10.1016/S0079-7421(08)60422-3", "2")
chap("R126", ["Baddeley, A. D.", "Hitch, G."], 1974, "Working memory", "Psychology of Learning and Motivation", ["Bower, G. H."], "47-89", "Academic Press", "10.1016/S0079-7421(08)60452-1", "8")
chap("R127", ["Ross, L."], 1977, "The intuitive psychologist and his shortcomings: Distortions in the attribution process", "Advances in Experimental Social Psychology", ["Berkowitz, L."], "173-220", "Academic Press", "10.1016/S0065-2601(08)60357-3", "10")
chap("R128", ["Petty, R. E.", "Cacioppo, J. T."], 1986, "The elaboration likelihood model of persuasion", "Advances in Experimental Social Psychology", ["Berkowitz, L."], "123-205", "Academic Press", "10.1016/S0065-2601(08)60214-2", "19")
chap("R129", ["Bem, D. J."], 1972, "Self-perception theory", "Advances in Experimental Social Psychology", ["Berkowitz, L."], "1-62", "Academic Press", "10.1016/S0065-2601(08)60024-6", "6")
chap("R130", ["Schwartz, S. H."], 1992, "Universals in the content and structure of values: Theoretical advances and empirical tests in 20 countries", "Advances in Experimental Social Psychology", ["Zanna, M. P."], "1-65", "Academic Press", "10.1016/S0065-2601(08)60281-6", "25")
chap("R131", ["Higgins, E. T."], 1998, "Promotion and prevention: Regulatory focus as a motivational principle", "Advances in Experimental Social Psychology", ["Zanna, M. P."], "1-46", "Academic Press", "10.1016/S0065-2601(08)60381-0", "30")
chap("R132", ["Steele, C. M."], 1988, "The psychology of self-affirmation: Sustaining the integrity of the self", "Advances in Experimental Social Psychology", ["Berkowitz, L."], "261-302", "Academic Press", "10.1016/S0065-2601(08)60229-4", "21")
chap("R133", ["Fazio, R. H."], 1990, "Multiple processes by which attitudes guide behavior: The MODE model as an integrative framework", "Advances in Experimental Social Psychology", ["Zanna, M. P."], "75-109", "Academic Press", "10.1016/S0065-2601(08)60318-4", "23")
chap("R134", ["Greenberg, J.", "Pyszczynski, T.", "Solomon, S."], 1986, "The causes and consequences of a need for self-esteem: A terror management theory", "Public Self and Private Self", ["Baumeister, R. F."], "189-212", "Springer", "10.1007/978-1-4613-9564-5_10")
chap("R135", ["Tajfel, H.", "Turner, J. C."], 1979, "An integrative theory of intergroup conflict", "The social psychology of intergroup relations", ["Austin, W. G.", "Worchel, S."], "33-47", "Brooks/Cole")
chap("R136", ["Main, M.", "Solomon, J."], 1990, "Procedures for identifying infants as disorganized/disoriented during the Ainsworth Strange Situation", "Attachment in the preschool years: Theory, research, and intervention", ["Greenberg, M. T.", "Cicchetti, D.", "Cummings, E. M."], "121-160", "University of Chicago Press")
chap("R137", ["Rescorla, R. A.", "Wagner, A. R."], 1972, "A theory of Pavlovian conditioning: Variations in the effectiveness of reinforcement and nonreinforcement", "Classical conditioning II: Current research and theory", ["Black, A. H.", "Prokasy, W. F."], "64-99", "Appleton-Century-Crofts")
chap("R138", ["Deci, E. L.", "Ryan, R. M."], 1980, "The empirical exploration of intrinsic motivational processes", "Advances in Experimental Social Psychology", ["Berkowitz, L."], "39-80", "Academic Press", "10.1016/S0065-2601(08)60130-6", "13")

# --- Non-English sources ---------------------------------------------------------
art("R139", ["Binet, A.", "Simon, T."], 1904, "Méthodes nouvelles pour le diagnostic du niveau intellectuel des anormaux", "L'Année psychologique", "11", "1", "191-244", "10.3406/psy.1904.3675", "non_english", "fr")
art("R140", ["Zeigarnik, B."], 1927, "Das Behalten erledigter und unerledigter Handlungen", "Psychologische Forschung", "9", "1", "1-85", "", "non_english", "de")
art("R141", ["Wertheimer, M."], 1923, "Untersuchungen zur Lehre von der Gestalt. II", "Psychologische Forschung", "4", "1", "301-350", "10.1007/BF00410640", "non_english", "de")
art("R142", ["Lewin, K."], 1926, "Vorsatz, Wille und Bedürfnis", "Psychologische Forschung", "7", "1", "330-385", "10.1007/BF02424365", "non_english", "de")
art("R143", ["Muñiz, J.", "Elosua, P.", "Hambleton, R. K."], 2013, "Directrices para la traducción y adaptación de los tests: segunda edición", "Psicothema", "25", "2", "151-157", "10.7334/psicothema2013.24", "non_english", "es")
book("R144", ["Ebbinghaus, H."], 1885, "Über das Gedächtnis: Untersuchungen zur experimentellen Psychologie", "Duncker & Humblot", cat="non_english", lang="de")
book("R145", ["Freud, S."], 1900, "Die Traumdeutung", "Franz Deuticke", cat="non_english", lang="de")
book("R146", ["Piaget, J."], 1936, "La naissance de l'intelligence chez l'enfant", "Delachaux et Niestlé", cat="non_english", lang="fr")
book("R147", ["Köhler, W."], 1921, "Intelligenzprüfungen an Menschenaffen", "Springer", cat="non_english", lang="de")
book("R148", ["Piaget, J."], 1923, "Le langage et la pensée chez l'enfant", "Delachaux et Niestlé", cat="non_english", lang="fr")

# --- Preprints and further non-English articles ------------------------------
# These rows (R149-R164) were selected from live Crossref records (PsyArXiv,
# prefix 10.31234; Diagnostica, Psicothema, Psicologia: Reflexao e Critica,
# L'Annee psychologique) and frozen in candidates_registry.json, so their
# metadata comes from the registry rather than from memory.
import json as _json
from pathlib import Path as _Path

R.extend(_json.loads((_Path(__file__).with_name("candidates_registry.json")).read_text(encoding="utf-8")))
