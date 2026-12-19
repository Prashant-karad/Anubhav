"""The demo knowledge cards. Everything here is invented for the demo (plant, people, parts).

Written in simple shop-floor Hinglish: English technical words stay English, the Hindi is only the
connecting words. Every step has plain English too. Replace with real fault stories later.
"""

from app.schemas import Card, CardType, Part, Setting, Step


def S(text, en, quote, *, tool="", minutes=None, key="", why="", warn="") -> Step:
    return Step(
        text=text, text_en=en, quote=quote, tool=tool, minutes=minutes,
        key_point=key, reason=why, warning=warn,
    )  # fmt: skip


SPINDLE_ALARM = Card(
    type=CardType.FIX,
    title="Spindle drive overheat alarm: cabinet filter साफ़ करो",
    title_en="Spindle drive overheat alarm: clean the cabinet filter",
    language="hi-IN",
    symptoms=[
        "Spindle drive का overheat alarm आता है",
        "Cycle के बीच में machine रुक जाती है",
        "Cabinet के fan से हवा बहुत कम आती है",
    ],
    problem="Spindle drive का alarm आता है और machine बीच में रुक जाती है।",
    cause="Cabinet fan का filter oil mist से जाम हो जाता है, हवा नहीं निकलती, इसलिए drive गरम होता है। "
    "Drive खराब नहीं होता।",
    ppe=["Safety shoes", "Insulated gloves", "Safety glasses (air gun चलाते समय)"],
    safety=[
        "Main isolator OFF करो और अपना lock लगाओ",
        "Isolator पर tag लगाओ: 'Maintenance चल रहा है'",
        "Cabinet खोलने से पहले 5 मिनट रुको, drive में charge रहता है",
    ],
    tools=[
        "Lock और tag kit",
        "Philips screwdriver",
        "Air gun (max 4 bar)",
        "साफ़ cotton cloth",
        "Torch",
    ],
    parts=[Part(name="Cabinet fan filter (spare)", part_number="FLT-250", qty="1")],
    time_minutes=40,
    skill="Beginner",
    if_not_fixed="Filter साफ़ है फिर भी alarm आए तो देखो fan घूम रहा है या नहीं। Fan बंद है तो "
    "maintenance head को बुलाओ। Drive खुद मत खोलो।",
    steps=[
        S(
            "Cabinet के fan outlet पर हाथ रखकर हवा check करो",
            "Hold your hand at the cabinet fan outlet and check the airflow",
            "सबसे पहले fan के पास हाथ लगाके देखा, हवा कम थी",
            minutes=1,
            key="हवा कम है तो filter जाम है",
            why="Alarm overheat का है, इसलिए पहले हवा देखते हैं, drive नहीं",
        ),
        S(
            "Isolator OFF, lock और tag लगाओ, फिर 5 मिनट रुको",
            "Switch off the main isolator, lock and tag it, then wait 5 minutes",
            "main switch off किया, lock लगाया, पाँच मिनट रुका",
            minutes=6,
            tool="Lock और tag kit",
            warn="5 मिनट से पहले cabinet मत खोलो",
            why="Drive के अंदर charge रहता है",
        ),
        S(
            "Cabinet door खोलो और filter cover के 2 screws निकालो",
            "Open the cabinet door and remove the 2 screws of the filter cover",
            "door खोला, filter cover के दो screw निकाले",
            minutes=2,
            tool="Philips screwdriver",
        ),
        S(
            "Filter बाहर निकालो और देखो कितना oil जमा है",
            "Take the filter out and see how much oil has collected",
            "filter बाहर निकाला, पूरा oil mist से भरा था",
            minutes=1,
            key="Filter को धीरे रखो, oil टपकेगा",
        ),
        S(
            "Filter को अंदर की तरफ़ से बाहर की तरफ़ air gun से साफ़ करो",
            "Blow the filter clean with the air gun, from inside to outside",
            "air gun से अंदर से बाहर फूँका",
            minutes=5,
            tool="Air gun (max 4 bar)",
            warn="Safety glasses पहनो। Air gun drive की तरफ़ मत करो",
            why="बाहर से फूँकने पर dirt और अंदर धँस जाती है",
        ),
        S(
            "Oil ज़्यादा हो तो cloth से पोंछो और filter को 10 मिनट सूखने दो",
            "Wipe off extra oil and let the filter dry for 10 minutes",
            "cloth से पोंछा, दस मिनट सुखाया",
            minutes=10,
            tool="Cotton cloth",
            key="गीला filter वापस मत लगाओ",
            why="गीला filter dust पकड़ता है और जल्दी जाम हो जाता है",
        ),
        S(
            "Fan blades साफ़ करो और हाथ से घुमाकर देखो कि कुछ फँस तो नहीं रहा",
            "Clean the fan blades and spin them by hand to see nothing is stuck",
            "fan blade साफ़ किए, हाथ से घुमाके देखा",
            minutes=3,
            tool="Cotton cloth",
        ),
        S(
            "Filter वापस लगाओ और cover के screws कसो",
            "Refit the filter and tighten the cover screws",
            "filter वापस लगाया, screw कस दिए",
            minutes=2,
            tool="Philips screwdriver",
        ),
        S(
            "Cabinet door बंद करो, lock और tag हटाओ, isolator ON करो",
            "Close the cabinet door, remove lock and tag, switch the isolator ON",
            "door बंद किया, lock हटाया, isolator ON किया",
            minutes=2,
            warn="ON करने से पहले देख लो कि cabinet में किसी का हाथ नहीं है",
        ),
        S(
            "Alarm reset करो और spindle को 5 मिनट 3000 RPM पर चलाओ",
            "Reset the alarm and run the spindle for 5 minutes at 3000 RPM",
            "alarm reset मारा, पाँच मिनट तीन हज़ार RPM पर चलाया",
            minutes=6,
            key="बीच-बीच में fan outlet पर हवा check करते रहो",
        ),
    ],
    checks=[
        "Alarm दोबारा नहीं आया",
        "Fan outlet पर अच्छी हवा आ रही है",
        "5 मिनट बाद drive body गरम है पर हाथ टिक जाता है",
    ],
)

FIXTURE_4417 = Card(
    type=CardType.SETUP,
    title="Part 4417: fixture और offset सेट करो",
    title_en="Part 4417: set the fixture and work offset",
    language="hi-IN",
    part_number="4417",
    problem="Part 4417 के लिए fixture लगाना और work offset (G54) सेट करना।",
    ppe=["Safety shoes", "Cut-resistant gloves"],
    safety=[
        "Spindle पूरा रुका हो और door का interlock चालू हो",
        "भारी fixture अकेले मत उठाओ, 15 kg से ऊपर है, helper लो",
    ],
    tools=[
        "Torque wrench (0 से 60 Nm)",
        "Dial indicator",
        "Edge finder",
        "Brush और cloth",
        "Go/No-go gauge",
    ],
    time_minutes=45,
    skill="Experienced",
    if_not_fixed="पहला part gauge में fail हो तो offset दोबारा लो। फिर भी fail हो तो fixture की "
    "locating pins घिसी हो सकती हैं, supervisor को बताओ।",
    steps=[
        S(
            "Table और fixture की सतह साफ़ करो, chips बिल्कुल न रहें",
            "Clean the table and fixture surface, leave no chips",
            "पहले table और fixture दोनों साफ़ किए",
            minutes=5,
            tool="Brush और cloth",
            why="एक छोटी chip भी part को टेढ़ा बिठा देती है",
        ),
        S(
            "Locating pins साफ़ करो और घिसी हुई तो नहीं देखो",
            "Clean the locating pins and check they are not worn",
            "pins साफ़ किए, घिसे नहीं थे",
            minutes=3,
            key="Pin पर चमकीला निशान हो तो घिसी है",
        ),
        S(
            "Fixture को table पर रखो और bolts हाथ से हल्के कसो",
            "Place the fixture on the table and snug the bolts by hand",
            "fixture रखा, bolt हाथ से हल्के कसे",
            minutes=4,
        ),
        S(
            "Dial indicator से fixture की सीध देखो, 0.02 mm से ज़्यादा फ़र्क़ न हो",
            "Check fixture alignment with the dial indicator, within 0.02 mm",
            "dial से सीध देखी, दो सौ में रखी",
            minutes=8,
            tool="Dial indicator",
            warn="Indicator की सुई को झटका मत दो",
        ),
        S(
            "Bolts को star pattern में 40 Nm पर कसो",
            "Tighten the bolts to 40 Nm in a star pattern",
            "क्रम से चालीस Nm पर कसा",
            minutes=5,
            tool="Torque wrench",
            key="एक-एक करके नहीं, cross में कसो",
            why="एक तरफ़ ज़्यादा कसने से fixture टेढ़ा हो जाता है",
        ),
        S(
            "Edge finder से X और Z का work offset लो और G54 में डालो",
            "Take X and Z work offset with the edge finder and enter it in G54",
            "edge finder से X Z लिया, G54 में डाला",
            minutes=10,
            tool="Edge finder",
            warn="Offset डालने के बाद एक बार screen पर वैल्यू दोबारा पढ़ो",
        ),
        S(
            "पहला part बनाओ और gauge से नापो",
            "Make the first part and measure it with the gauge",
            "पहला part बनाया, gauge से नापा",
            minutes=10,
            tool="Go/No-go gauge",
            key="पहला part pass हो तभी batch शुरू करो",
        ),
    ],
    settings=[
        Setting(
            name="Fixture bolt torque",
            from_value="-",
            to_value="40 Nm",
            undo_when="Fixture बदलने पर",
        ),
        Setting(
            name="G54 X offset",
            from_value="पिछले job की value",
            to_value="Edge finder से नई",
            undo_when="हर नए setup पर",
        ),
        Setting(name="Alignment limit", from_value="-", to_value="0.02 mm", undo_when=""),
    ],
    checks=["पहला part gauge में pass", "Fixture में कोई हिलावट नहीं"],
)

COOLANT_TUNE = Card(
    type=CardType.TUNING,
    title="गर्मी में coolant pressure बढ़ाओ",
    title_en="Raise coolant pressure in summer",
    language="hi-IN",
    problem="गर्मी में coolant जल्दी गरम होता है और finish खुरदरा आता है।",
    cause="Coolant गरम होकर पतला पड़ता है, cutting zone में कम पहुँचता है।",
    ppe=["Safety glasses", "Safety shoes"],
    safety=[],  # the expert named no hazard, so a supervisor must confirm (demo of that rule)
    tools=["Refractometer", "Pressure gauge"],
    time_minutes=15,
    skill="Experienced",
    if_not_fixed="Pressure बढ़ाने के बाद भी finish खराब हो तो coolant concentration check करवाओ।",
    steps=[
        S(
            "Coolant tank का temperature और concentration देखो",
            "Check coolant tank temperature and concentration",
            "पहले tank का temperature और concentration देखा",
            minutes=3,
            tool="Refractometer",
        ),
        S(
            "Coolant pressure 6 bar से 8 bar करो",
            "Raise coolant pressure from 6 bar to 8 bar",
            "pressure छह से आठ बार किया",
            minutes=2,
            tool="Pressure gauge",
            why="ज़्यादा pressure से coolant cutting zone तक पहुँचता है",
        ),
        S(
            "पाँच parts बनाओ और finish देखो",
            "Make five parts and check the finish",
            "पाँच part निकाले और finish देखा",
            minutes=10,
        ),
    ],
    settings=[
        Setting(
            name="Coolant pressure", from_value="6 bar", to_value="8 bar", undo_when="सर्दी आने पर"
        )
    ],
    checks=["Finish smooth आए"],
)

TAPER_NOISE = Card(
    type=CardType.FIX,
    title="Spindle से vibration और noise: taper साफ़ करो",
    title_en="Spindle vibration and noise: clean the taper",
    language="hi-IN",
    symptoms=[
        "High RPM पर spindle से घर्र-घर्र आवाज़",
        "Part पर chatter marks",
        "Tool holder कसने पर भी हिलता है",
    ],
    problem="Spindle से तेज़ आवाज़ और vibration आती है, finish खराब।",
    cause="Spindle taper या tool holder पर chip या oil की परत होती है, इसलिए tool सही नहीं बैठता।",
    ppe=["Safety glasses", "Gloves"],
    safety=[
        "Spindle पूरा रुका हो",
        "Tool change के समय हाथ taper के पास न रखो",
        "Spindle को हाथ से घुमाने से पहले machine को manual mode में डालो",
    ],
    tools=["Taper cleaning brush", "Lint-free cloth", "Spindle taper gauge", "Light oil"],
    time_minutes=20,
    skill="Beginner",
    if_not_fixed="Taper साफ़ करने के बाद भी आवाज़ रहे तो bearing की जाँच के लिए maintenance को बुलाओ। Machine लंबा मत चलाओ।",
    steps=[
        S(
            "Tool holder निकालो और उसका taper देखो",
            "Remove the tool holder and look at its taper",
            "tool holder निकाला, taper देखा",
            minutes=2,
            key="Taper पर काले या चमकीले निशान हों तो गंदा है",
        ),
        S(
            "Holder का taper cloth से पोंछो",
            "Wipe the holder taper with a cloth",
            "holder का taper cloth से पोंछा",
            minutes=2,
            tool="Lint-free cloth",
        ),
        S(
            "Spindle के अंदर का taper brush से साफ़ करो",
            "Clean the inside of the spindle taper with the brush",
            "spindle के अंदर brush चलाया",
            minutes=4,
            tool="Taper cleaning brush",
            warn="Brush को अंदर ज़ोर से मत घुमाओ",
            why="ज़ोर से घुमाने पर taper पर खरोंच आ सकती है",
        ),
        S(
            "Taper पर बहुत हल्का oil cloth से लगाओ",
            "Apply a very light film of oil to the taper with a cloth",
            "हल्का सा oil लगाया",
            minutes=1,
            tool="Light oil",
            key="Oil की सिर्फ़ पतली परत, टपकना नहीं चाहिए",
        ),
        S(
            "Holder वापस लगाओ और spindle को 10 मिनट कम RPM पर चलाओ",
            "Refit the holder and run the spindle at low RPM for 10 minutes",
            "holder लगाया, दस मिनट कम RPM पर चलाया",
            minutes=11,
            key="धीरे-धीरे RPM बढ़ाओ, एक बार में नहीं",
        ),
    ],
    checks=["High RPM पर आवाज़ normal", "Part पर chatter marks नहीं"],
)

HYD_PRESSURE = Card(
    type=CardType.FIX,
    title="Hydraulic press slow है और pressure नहीं बन रहा",
    title_en="Hydraulic press is slow and pressure does not build",
    language="hi-IN",
    symptoms=[
        "Press बहुत slow चलता है",
        "Gauge 100-125 bar पर अटक जाता है, 180 तक नहीं जाता",
        "Pump से सीटी जैसी आवाज़",
    ],
    problem="Press धीरे चल रहा है और pressure 180 bar तक नहीं पहुँचता।",
    cause="Tank में oil कम या suction strainer जाम होने से pump हवा खींचता है। Pump खराब नहीं होता।",
    ppe=["Safety shoes", "Oil-resistant gloves", "Safety glasses"],
    safety=[
        "Press बंद करो और pressure release करो, gauge 0 आने तक रुको",
        "Ram को नीचे block/lock करके ही काम करो",
        "फ़र्श पर गिरा oil तुरंत पोंछो, कोई फिसल सकता है",
    ],
    tools=["Spanner set", "Oil drain tray", "साफ़ cloth", "Funnel", "Strainer cleaning brush"],
    parts=[Part(name="Hydraulic oil HLP 68", part_number="HLP-68", qty="जितना कम हो")],
    time_minutes=50,
    skill="Experienced",
    if_not_fixed="Oil और strainer ठीक हैं फिर भी pressure नहीं बने तो relief valve या pump खराब हो सकता है। Maintenance head को बुलाओ, खुद setting मत बदलो।",
    steps=[
        S(
            "Tank का oil level sight glass में देखो",
            "Check the oil level in the tank sight glass",
            "सबसे पहले tank का sight glass देखा, आधा था",
            minutes=2,
            why="Pump की सीटी का मतलब अक्सर oil कम है",
        ),
        S(
            "Pressure release और ram lock की safety पूरी करो",
            "Complete the safety: release pressure and lock the ram",
            "pressure release किया, ram को नीचे lock किया",
            minutes=5,
            warn="Gauge 0 होने से पहले कुछ मत खोलो",
        ),
        S(
            "Suction strainer का cover खोलो, tray लगाकर",
            "Open the suction strainer cover, with a tray underneath",
            "tray लगाके strainer खोला",
            minutes=5,
            tool="Spanner set + tray",
            warn="Oil अचानक बाहर आ सकता है, आँखें बचाओ",
        ),
        S(
            "Strainer बाहर निकालो और कचरा देखो",
            "Take out the strainer and look at the dirt",
            "strainer कचरे से भरा था",
            minutes=2,
        ),
        S(
            "Strainer brush और साफ़ oil से धोओ",
            "Wash the strainer with a brush and clean oil",
            "brush से साफ़ किया",
            minutes=10,
            tool="Strainer cleaning brush",
            key="किसी बारीक जाली को मत मोड़ो",
        ),
        S(
            "Strainer और cover वापस लगाओ, leak check करो",
            "Refit the strainer and cover, check for leaks",
            "strainer वापस लगाया, leak देखा",
            minutes=5,
        ),
        S(
            "Tank में वही grade (HLP 68) का oil डालो, MAX निशान तक",
            "Top up the tank with the same oil (HLP 68) up to the MAX mark",
            "वही HLP अड़सठ oil डाला",
            minutes=8,
            tool="Funnel",
            warn="दूसरा grade मत मिलाओ",
            why="अलग grade मिलाने से oil की quality बिगड़ती है",
        ),
        S(
            "Lock हटाओ और press बिना load के 3-4 cycle चलाओ ताकि हवा निकल जाए",
            "Remove the lock and run the press 3-4 cycles with no load to bleed the air",
            "बिना load के तीन-चार cycle चलाए",
            minutes=6,
            why="सिस्टम में फँसी हवा pressure बनने नहीं देती",
        ),
    ],
    checks=["Gauge 180 bar तक जाता है", "सीटी की आवाज़ बंद", "Cycle time पहले जैसा"],
)

INJ_WINTER = Card(
    type=CardType.TUNING,
    title="सर्दी में short shot: temperature और holding pressure बदलो",
    title_en="Short shot in winter: change temperature and holding pressure",
    language="hi-IN",
    symptoms=["Part के corner पूरे नहीं भरते (short shot)", "सर्दी के मौसम में ज़्यादा होता है"],
    problem="Cover part के कोने में short shot आ रहा है, ख़ासकर सर्दी में।",
    cause="Material ठंडा होकर जल्दी जम जाता है और corner तक नहीं पहुँचता।",
    ppe=["Heat-resistant gloves", "Safety glasses"],
    safety=[
        "Nozzle के पास हाथ मत ले जाओ, गरम रहता है",
        "Heater band छूने से पहले heater बंद करके ठंडा होने दो",
    ],
    tools=["Setting sheet", "Shot weight scale"],
    time_minutes=25,
    skill="Experienced",
    if_not_fixed="Part के किनारे पर flash दिखे तो बदलाव ज़्यादा है, वापस पुरानी value डालो। एक बार में दो से ज़्यादा setting मत बदलो।",
    steps=[
        S(
            "पुरानी values setting sheet में लिख लो",
            "Write down the old values on the setting sheet",
            "पहले पुरानी value लिख ली",
            minutes=2,
            tool="Setting sheet",
            why="वापस जाने के लिए पुरानी value ज़रूरी है",
        ),
        S(
            "Barrel Zone 3 temperature 215 से 225 °C करो",
            "Raise barrel Zone 3 temperature from 215 to 225 °C",
            "zone three दो सौ पंद्रह से पच्चीस किया",
            minutes=2,
            why="गरम material पतला होकर corner तक बहता है",
        ),
        S(
            "Temperature stable होने तक 10 मिनट रुको",
            "Wait 10 minutes for the temperature to stabilise",
            "दस मिनट रुका",
            minutes=10,
            key="बिना रुके shot मत निकालो",
        ),
        S(
            "Holding pressure 40 से 45 bar करो",
            "Raise holding pressure from 40 to 45 bar",
            "holding pressure चालीस से पैंतालीस किया",
            minutes=1,
            why="Corner में दबाव बना रहता है",
        ),
        S(
            "10 shot निकालो और हर part देखो",
            "Run 10 shots and look at every part",
            "दस shot निकाले, सब भरे आए",
            minutes=8,
            tool="Shot weight scale",
            key="सिर्फ़ दो setting बदलो, ज़्यादा नहीं",
        ),
    ],
    settings=[
        Setting(
            name="Barrel Zone 3 temperature",
            from_value="215 °C",
            to_value="225 °C",
            undo_when="गर्मी का मौसम आने पर",
        ),
        Setting(
            name="Holding pressure",
            from_value="40 bar",
            to_value="45 bar",
            undo_when="Part पर flash दिखे तो",
        ),
    ],
    checks=["10 में से 10 part पूरे भरे", "Part के किनारे पर flash नहीं"],
)

POUCH_CHANGEOVER = Card(
    type=CardType.SETUP,
    title="Pouch size changeover: 200 g से 500 g",
    title_en="Pouch size changeover: 200 g to 500 g",
    language="hi-IN",
    problem="Packing line पर नया pouch size लगाना।",
    ppe=["Heat-resistant gloves", "Safety shoes"],
    safety=[
        "Machine stop करके main isolator बंद करो",
        "Sealing jaw गरम होते हैं, ठंडे होने दो या gloves पहनो",
        "Jaw के बीच कभी उँगली मत डालो",
    ],
    tools=["Allen key set", "Spanner 13 mm", "Print sample pouch", "Leak test के लिए पानी"],
    time_minutes=35,
    skill="Experienced",
    if_not_fixed="Seal बार-बार खुले तो jaw temperature 5 °C बढ़ाकर दोबारा देखो। फिर भी खुले तो film roll की quality check करवाओ।",
    steps=[
        S(
            "Film का roll बदलो और film को path में डालो",
            "Change the film roll and thread the film through the path",
            "पहले film का roll बदला",
            minutes=8,
        ),
        S(
            "Former को नए size (500 g) पर सेट करो",
            "Set the former to the new size (500 g)",
            "former नए size पर लगाया",
            minutes=8,
            tool="Allen key set",
            why="Film उसी से मुड़कर tube बनती है, यह ग़लत तो आगे सब ग़लत",
        ),
        S(
            "Sealing jaw का gap देखो, film सही दबनी चाहिए",
            "Check the sealing jaw gap so the film is pressed evenly",
            "jaw gap देखा",
            minutes=5,
            tool="Spanner 13 mm",
            warn="Jaw के बीच उँगली मत डालो",
        ),
        S(
            "Eye mark sensor को print mark पर लाओ",
            "Align the eye mark sensor on the print mark",
            "eye mark sensor को print mark पर लाया",
            minutes=4,
            why="Sensor mark पर न हो तो print कट जाता है",
        ),
        S(
            "Cut length की value नए size के हिसाब से डालो",
            "Enter the cut length for the new size",
            "cut length नए size की डाली",
            minutes=3,
            why="Cut length ग़लत हो तो seal माल के ऊपर आ जाती है",
        ),
        S(
            "5-6 pouch बिना माल के चलाओ और seal देखो",
            "Run 5-6 empty pouches and look at the seal",
            "पाँच-छह pouch बिना माल के चलाए",
            minutes=5,
        ),
        S(
            "एक pouch में पानी भरके दबाओ, leak नहीं होना चाहिए",
            "Fill one pouch with water and press it, there must be no leak",
            "एक pouch में पानी भरके दबाया",
            minutes=3,
            tool="पानी",
            key="Print सीधा और पूरा दिखे तब ही माल चढ़ाओ",
        ),
    ],
    settings=[
        Setting(
            name="Pouch size", from_value="200 g", to_value="500 g", undo_when="अगले changeover पर"
        ),
        Setting(
            name="Cut length", from_value="पुरानी size की", to_value="500 g के हिसाब से", undo_when=""
        ),
    ],
    checks=["Seal हाथ से खींचने पर खुले नहीं", "Print सीधा और पूरा", "Pouch में leak नहीं"],
)
