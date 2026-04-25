import re


CATEGORY_RULES = {
    "taxi": [r"\byandex go\b", r"\bmytaxi\b", r"\buber\b", r"\btaxi\b"],
    "cafe": [r"\bcafe\b", r"\bcoffee\b", r"\bbar\b", r"\btea\b"],
    "grocery": [r"\bkorzinka\b", r"\bhavas\b", r"\bmakro\b", r"\bgrocery\b", r"\bsupermarket\b"],
    "online_shopping": [r"\buzum\b", r"\bwildberries\b", r"\bozon\b", r"\baliexpress\b", r"\bamazon\b"],
    "subscription": [r"\bnetflix\b", r"\bspotify\b", r"\bapple\b", r"\bgoogle\b", r"\bsubscription\b"],
    "transfer": [r"\btransfer\b", r"\bp2p\b", r"\bcard2card\b"],
    "salary": [r"\bsalary\b", r"\bpayroll\b", r"\bmaosh\b"],
}


def detect_category(merchant_name: str, tx_type: str = "expense") -> str:
    if tx_type == "income":
        return "income"
    if not merchant_name:
        return "other"

    text = merchant_name.lower().strip()
    for category, patterns in CATEGORY_RULES.items():
        if any(re.search(pattern, text) for pattern in patterns):
            return category
    return "other"
