
import os, json, re
def _load_senders():
    here = os.path.dirname(os.path.abspath(__file__))
    for p in (os.path.join(here, 'senders.json'), os.path.join(os.path.dirname(here), 'senders.json')):
        if os.path.isfile(p):
            return json.load(open(p, encoding='utf-8'))
    raise SystemExit('senders.json not found: copy senders.example.json to senders.json and fill in your own sender lists')
def _own_rx():
    return _load_senders()['own_address_regex']
# (category, bucket, regex over "addr name" lowercase)
RULES=[
('Spam folder','Junk',r'^$'),
('Own address','Decide', _own_rx()),
('Bank and card alerts','Keep',r'(chase\.com|capitalone|citi(bank|cards)?\.com|citi\.com|bankofamerica|wellsfargo|discover\.com|americanexpress|synchrony|fcu\.org|creditunion|edfinancial|navient|sallie|nelnet|paypal|venmo|uphold|coinbase|fidelity|vanguard|schwab|etrade|robinhood|ally\.com|usaa|regions\.com)'),
('Shopping orders and shipping','Keep',r'(auto-confirm@amazon|ship-confirm@amazon|shipment-tracking@amazon|order-update@amazon|digital-no-reply@amazon|payments-messages@amazon|returns@amazon|@amazon\.com|do_not_reply@apple|no_reply@email\.apple|apple\.com|ebay@ebay|members\.ebay|usps|ups\.com|fedex|dhl|walmart\.com|target\.com|bestbuy|newegg\.com.*(order|ship)|orders?@|receipts?@|shipping@|ship@|noreply@shopify)'),
('Gaming accounts','Keep',r'(battle\.net|blizzard\.com|steampowered|steamcommunity|ncsoft|daybreakgames|soe\.sony|station\.sony|playstation|sonyentertainmentnetwork|xbox\.com|microsoft\.com|epicgames|riotgames|ea\.com|origin\.com|twitch|discord|warmane|curse|wowhead|gog\.com|humblebundle|square-enix|ubisoft|rockstargames|bethesda|trionworlds|arena\.net|guildwars|hirezstudios|uscav)'),
('Utilities, phone and internet','Keep',r'(att-mail|att\.com|att\.net|cox\.com|cox\.net|verizon|tmobile|t-mobile|sprint|charter|spectrum|atmos|centerpoint)'),
('Government','Keep',r'(\.gov$|\.gov\b|irs\.|ssa\.gov|usps\.gov)'),
('Insurance','Keep',r'(geico|progressive|allstate|statefarm|economicalins|expertinsllc|libertymutual|farmers|bcbs|bluecross|humana|aetna|cigna|unitedhealth|uhc\.com|metlife)'),
('Medical and pharmacy','Keep',r'(mychart|klara|practicemailer|cpap\.com|walgreens|cvs\.com/rx|express-scripts|optum|labcorp|questdiagnostics|followmyhealth|healow|patientportal)'),
('Account security and sign-in','Keep',r'(accounts\.google|no-reply@google|noreply-accounts|google-noreply|voice-noreply|security|verify|verification|password|login|signin|accounts?@)'),
('Old school','Decide',r'(\.edu\b|alumni|natmatch|ashp\.org)'),
('Old work','Decide',r'(cvscaremark|cvs\.com|cvshealth|walgreens\.com|old-employer\.example)'),
('Job search','Decide',r'(indeed|monster\.com|careerbuilder|linkedin|ziprecruiter|glassdoor|jobs|careers|recruit|invalidemail\.com|taleo|icims|workday)'),
('Social and dating','Junk',r'(facebookmail|facebook\.com|twitter|myspace|eharmony|match\.com|okcupid|plentyoffish|meetup|nextdoor|instagram|pinterest|reddit|tumblr|classmates)'),
('Professional newsletters (pharmacy and medical)','Junk',r'(aphanet|pharmacist|pharmacylearning|pharmacytimes|drugtopics|advanstar|medscape|epocrates|lexi\.com|ajmc|sermo|doximity|wolterskluwer|uptodate|ashp|nabp|pharmacyquality|uspharmacist|beckers|fiercepharma|healio|mdlinx|pri-med|powerpak|freece|cecity|rxschool)'),
('People-search opt-out mail','Decide',r'(peoplesearch|truepeoplesearch|fastpeoplesearch|cyberbackgroundchecks|usphonebook|spokeo|whitepages|beenverified|intelius|mylife|radaris|peoplefinders|thatsthem|instantcheckmate|truthfinder|advancedbackgroundchecks|searchpeoplefree|peoplelooker|clustrmaps|nuwber)'),
('Retail and brand promos','Junk',r'(newegg|midwayusa|brownells|cabelas|basspro|academy|fieldsupply|etsy|samsclub|costco|homedepot|lowes|kohls|jcpenney|macys|oldnavy|gap\.com|bestbuy.*(email|news)|groupon|livingsocial|dealextreme|buy\.com|rakuten|overstock|wayfair|tigerdirect|woot|monoprice|sportsmans|cheaperthandirt|ridgid|ridgidmail|harborfreight|northerntool|totaram|shopifyemail|chapman|sparrowslockpicks|leviton|myheritage|heritage\.org|nra\.org|gab\.com|bosnerdley|tripmasters|nfl\.com|patreon|tradingview.*hello|zizzle|strength\.club|esportafitness|lafitness|chrono24|louisiananursery|medifast|xboxreps)'),
('Freemail person','Decide',r'@(gmail|yahoo|hotmail|aol|comcast|cox|charter|att|bellsouth|msn|live|outlook|icloud|me|mac|sbcglobal|verizon|earthlink|ymail|messaging\.sprintpcs|vtext|txt\.att)\.'),
]
PROMO_ADDR=re.compile(r'^(news|newsletter|newsletters|deals?|offers?|promo|promotions|marketing|info|infocenter|email|e-?mail|mail|hello|sale|sales|specials|events?|updates?|update|digest|communications?|editor|eblast|enews|store)[^@]*@|@(e|em|email|emails|mail|mailer|mailing|news|e-news|info|m|send|engage|message|messages|comms|communication|marketing|promo|offers|e2|e3|mkt)\d*\.|ccsend|mcsv|rsgsv|exacttarget|sendgrid|mcdlv|messages\d+\.com|wbxmail',re.I)
def classify(addr,name,top,spam,n):
    s=(addr+' '+name).lower()
    if spam>=n/2: return 'Spam folder','Junk'
    for c,b,rx in RULES[1:]:
        if re.search(rx,s): 
            if c in('Bank and card alerts','Shopping orders and shipping','Gaming accounts','Utilities, phone and internet','Insurance') and PROMO_ADDR.search(addr) and top in('PROMOTIONS',''):
                return c.split(' ')[0]+' promos','Junk'
            return c,b
    if PROMO_ADDR.search(addr) or top=='PROMOTIONS': return 'Other promos and newsletters','Junk'
    return None,None
