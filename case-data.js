// Made by engine/export.py from a checked case. Do not edit by hand.
const CASE = {
 "buyer": "Savitri Sharma",
 "language": "hi",
 "lines": [
  {
   "said": "Madam, FD से अच्छा एक plan है हमारे पास, Amaltas Life का। यह बिल्कुल FD जैसा ही है।",
   "start": 9.254,
   "end": 15.83,
   "time": "0:09",
   "type": "product_nature",
   "topic": "What kind of product it is",
   "topicLocal": "यह किस तरह का product है",
   "verdict": "contradicted",
   "headline": "The policy describes a different kind of product.",
   "headlineLocal": "Policy के हिसाब से यह अलग तरह का product है।",
   "how": "Judged by Sarvam Prism, 95% probability",
   "caption": "Page 1 of the policy, clause 1, Nature of this product",
   "passages": [
    "This is a non-linked, participating life insurance policy. It is not a fixed deposit or any other bank deposit, and it is not covered by deposit insurance. The bank acts only as a distributor."
   ],
   "marks": [
    {
     "page": 1,
     "box": [
      0.12656187021362353,
      0.42160775370581527,
      0.8424022571543732,
      0.45153933865450396
     ]
    }
   ],
   "ask": {
    "en": "Show me in writing what kind of product this is, and when I get my money back.",
    "local": "लिखकर बताइए कि यह किस तरह का product है, और मेरा पैसा कब वापस मिलेगा।"
   },
   "speech": "media/say-0.mp3"
  },
  {
   "said": "इसमें आपको 12% guaranteed return मिलेगा, हर साल।",
   "start": 16.215,
   "end": 24.829,
   "time": "0:16",
   "type": "guaranteed_return",
   "topic": "Yearly return",
   "topicLocal": "सालाना return",
   "verdict": "contradicted",
   "headline": "About 0.38% a year is guaranteed, not 12%.",
   "headlineLocal": "पक्का सिर्फ़ लगभग 0.38% सालाना है, 12% नहीं।",
   "how": "Worked out in code from the figures in the policy",
   "caption": "Page 1 of the policy, Policy schedule",
   "passages": [
    "Policyholder: Savitri Sharma ; Age at entry: 62 years ; Annual premium: Rs. 1,00,000 ; Premium payment term: 5 years ; Policy term: 15 years ; Sum assured on death: Rs. 10,00,000 ; Guaranteed maturity benefit: Rs. 5,25,000 ;"
   ],
   "marks": [
    {
     "page": 1,
     "box": [
      0.13180169286577992,
      0.27060548779662136,
      0.4647427173564647,
      0.28159267410057703
     ]
    },
    {
     "page": 1,
     "box": [
      0.13180169286577992,
      0.29198595825724455,
      0.37883293049471534,
      0.3029731445612003
     ]
    },
    {
     "page": 1,
     "box": [
      0.13180169286577992,
      0.3133664287178678,
      0.38817314212106113,
      0.32435361502182347
     ]
    },
    {
     "page": 1,
     "box": [
      0.13180169286577992,
      0.35612736963911423,
      0.4647427173564647,
      0.36711455594306996
     ]
    }
   ],
   "ask": {
    "en": "Where is 12% written? Show me.",
    "local": "12% कहाँ लिखा है? दिखाइए।"
   },
   "speech": "media/say-1.mp3"
  },
  {
   "said": "कोई tension नहीं, आप जब चाहें पूरा पैसा निकाल सकती हैं।",
   "start": 28.479,
   "end": 31.769,
   "time": "0:28",
   "type": "withdrawal",
   "topic": "Taking money out",
   "topicLocal": "पैसा निकालना",
   "verdict": "contradicted",
   "headline": "You cannot take the money out whenever you like.",
   "headlineLocal": "आप जब चाहें पैसा नहीं निकाल सकते।",
   "how": "Judged by Sarvam Prism, 96% probability",
   "caption": "Page 1 of the policy, clauses 6 and 7",
   "passages": [
    "The policy acquires a surrender value only after two full years' premiums have been paid. No amount is payable on withdrawal before that date.",
    "The surrender value may be substantially lower than the total premiums paid, particularly in the early policy years."
   ],
   "marks": [
    {
     "page": 1,
     "box": [
      0.12615880693268844,
      0.7400228050171037,
      0.8230552196694881,
      0.7696693272519954
     ]
    },
    {
     "page": 1,
     "box": [
      0.12575574365175332,
      0.8072976054732041,
      0.8391777509068924,
      0.8363740022805017
     ]
    }
   ],
   "ask": {
    "en": "If I need the money after one year, how much do I get?",
    "local": "अगर एक साल बाद पैसे चाहिए, तो कितना मिलेगा?"
   },
   "speech": "media/say-2.mp3"
  },
  {
   "said": "साल का ₹1,00,000 और सिर्फ 5 साल तक भरना है।",
   "start": 35.211,
   "end": 38.746,
   "time": "0:35",
   "type": "premium_amount",
   "topic": "Yearly premium",
   "topicLocal": "सालाना premium",
   "verdict": "written",
   "headline": "The yearly premium of ₹1,00,000 is written down.",
   "headlineLocal": "₹1,00,000 का सालाना premium लिखा हुआ है।",
   "how": "Worked out in code from the figures in the policy",
   "caption": "Page 1 of the policy, Policy schedule",
   "passages": [
    "Policyholder: Savitri Sharma ; Age at entry: 62 years ; Annual premium: Rs. 1,00,000 ; Premium payment term: 5 years ; Policy term: 15 years ; Sum assured on death: Rs. 10,00,000 ; Guaranteed maturity benefit: Rs. 5,25,000 ;"
   ],
   "marks": [
    {
     "page": 1,
     "box": [
      0.13180169286577992,
      0.27060548779662136,
      0.4647427173564647,
      0.28159267410057703
     ]
    }
   ],
   "ask": null,
   "speech": "media/say-3.mp3"
  },
  {
   "said": "साल का ₹1,00,000 और सिर्फ 5 साल तक भरना है।",
   "start": 35.211,
   "end": 38.746,
   "time": "0:35",
   "type": "premium_term",
   "topic": "Years of paying",
   "topicLocal": "कितने साल भरना है",
   "verdict": "written",
   "headline": "Paying for 5 years is written down.",
   "headlineLocal": "5 साल तक भरना लिखा हुआ है।",
   "how": "Worked out in code from the figures in the policy",
   "caption": "Page 1 of the policy, Policy schedule",
   "passages": [
    "Policyholder: Savitri Sharma ; Age at entry: 62 years ; Annual premium: Rs. 1,00,000 ; Premium payment term: 5 years ; Policy term: 15 years ; Sum assured on death: Rs. 10,00,000 ; Guaranteed maturity benefit: Rs. 5,25,000 ;"
   ],
   "marks": [
    {
     "page": 1,
     "box": [
      0.13180169286577992,
      0.29198595825724455,
      0.37883293049471534,
      0.3029731445612003
     ]
    }
   ],
   "ask": null,
   "speech": "media/say-4.mp3"
  },
  {
   "said": "ऊपर से अगर आपको कुछ हो गया तो family को ₹10,00,000 मिलेंगे।",
   "start": 39.144,
   "end": 43.25,
   "time": "0:39",
   "type": "death_benefit",
   "topic": "Paid on death",
   "topicLocal": "मौत होने पर",
   "verdict": "written",
   "headline": "The death benefit of ₹10,00,000 is written down.",
   "headlineLocal": "₹10,00,000 का death benefit लिखा हुआ है।",
   "how": "Worked out in code from the figures in the policy",
   "caption": "Page 1 of the policy, Policy schedule",
   "passages": [
    "Policyholder: Savitri Sharma ; Age at entry: 62 years ; Annual premium: Rs. 1,00,000 ; Premium payment term: 5 years ; Policy term: 15 years ; Sum assured on death: Rs. 10,00,000 ; Guaranteed maturity benefit: Rs. 5,25,000 ;"
   ],
   "marks": [
    {
     "page": 1,
     "box": [
      0.13180169286577992,
      0.33474689917849104,
      0.47408292898281057,
      0.34573408548244666
     ]
    }
   ],
   "ask": null,
   "speech": "media/say-5.mp3"
  },
  {
   "said": "और इसके साथ free health cover भी है। hospital का खर्चा भी इसी में आ जाता है।",
   "start": 43.66,
   "end": 47.94,
   "time": "0:43",
   "type": "other_cover",
   "topic": "Extra cover",
   "topicLocal": "अलग से cover",
   "verdict": "not_found",
   "headline": "Nothing in the policy mentions this.",
   "headlineLocal": "Policy में इसके बारे में कुछ नहीं लिखा है।",
   "how": "Sarvam Prism found the nearest clauses silent on this",
   "caption": "We read all of the policy and found nothing about this.",
   "passages": [],
   "marks": [],
   "ask": {
    "en": "Where in the policy is this cover written?",
    "local": "यह cover policy में कहाँ लिखा है?"
   },
   "speech": "media/say-6.mp3"
  },
  {
   "said": "नहीं madam, इसमें कोई charges नहीं हैं।",
   "start": 51.198,
   "end": 53.728,
   "time": "0:51",
   "type": "charges",
   "topic": "Charges",
   "topicLocal": "Charges",
   "verdict": "contradicted",
   "headline": "The policy does take charges.",
   "headlineLocal": "Policy में charges कटते हैं।",
   "how": "Judged by Sarvam Prism, 96% probability",
   "caption": "Page 2 of the policy, clause 9, Charges",
   "passages": [
    "A policy administration charge of Rs. 1,200 per year, and applicable taxes, are deducted under this policy."
   ],
   "marks": [
    {
     "page": 2,
     "box": [
      0.12535268037081823,
      0.1177309007981756,
      0.8681983071342201,
      0.14737742303306728
     ]
    }
   ],
   "ask": {
    "en": "How much is deducted each year in total?",
    "local": "हर साल कुल कितना कटेगा?"
   },
   "speech": "media/say-7.mp3"
  },
  {
   "said": "और पसंद ना आए तो 30 दिन के अंदर policy वापस कर सकती हैं।",
   "start": 54.105,
   "end": 57.907,
   "time": "0:54",
   "type": "free_look",
   "topic": "Returning the policy",
   "topicLocal": "Policy लौटाना",
   "verdict": "written",
   "headline": "The 30 days to return the policy are written down.",
   "headlineLocal": "Policy लौटाने के 30 दिन लिखे हुए हैं।",
   "how": "Worked out in code from the figures in the policy",
   "caption": "Page 2 of the policy, clause 11, Free look period",
   "passages": [
    "The policyholder may return this policy within 30 days of receiving it, for a refund of the premium paid less stamp duty and the cost of risk cover."
   ],
   "marks": [
    {
     "page": 2,
     "box": [
      0.12656187021362353,
      0.2385347821056865,
      0.4885972144667108,
      0.24952196840964216
     ]
    }
   ],
   "ask": null,
   "speech": "media/say-8.mp3"
  }
 ],
 "notFlagged": [
  {
   "said": "Market अच्छा रहा तो थोड़ा bonus भी मिल सकता है।",
   "why": "It was a “maybe”, not a promise."
  }
 ],
 "source": "recording",
 "paper": "policy",
 "transcript": [
  {
   "id": 1,
   "time": "0:00",
   "who": "Seller",
   "text": "नमस्ते सावित्री Madam, आपकी FD mature हो गई है।"
  },
  {
   "id": 2,
   "time": "0:03",
   "who": "Buyer",
   "text": "बहुत बढ़िया time है।"
  },
  {
   "id": 3,
   "time": "0:04",
   "who": "Buyer",
   "text": "हाँ बेटा, सोच रही थी कि फिर से FD करा दूँ।"
  },
  {
   "id": 4,
   "time": "0:09",
   "who": "Seller",
   "text": "Madam, FD से अच्छा एक plan है हमारे पास, Amaltas Life का।"
  },
  {
   "id": 5,
   "time": "0:13",
   "who": "Seller",
   "text": "यह बिल्कुल FD जैसा ही है।"
  },
  {
   "id": 6,
   "time": "0:16",
   "who": "Seller",
   "text": "इसमें आपको 12% guaranteed return मिलेगा, हर साल।"
  },
  {
   "id": 7,
   "time": "0:20",
   "who": "Buyer",
   "text": "12% पक्का है ना?"
  },
  {
   "id": 8,
   "time": "0:22",
   "who": "Seller",
   "text": "हाँ Madam, बिल्कुल पक्का।"
  },
  {
   "id": 9,
   "time": "0:25",
   "who": "Buyer",
   "text": "अगर बीच में पैसे की ज़रूरत पड़ गई तो?"
  },
  {
   "id": 10,
   "time": "0:28",
   "who": "Seller",
   "text": "कोई tension नहीं, आप जब चाहें पूरा पैसा निकाल सकती हैं।"
  },
  {
   "id": 11,
   "time": "0:32",
   "who": "Buyer",
   "text": "और पैसा कितने साल भरना पड़ेगा?"
  },
  {
   "id": 12,
   "time": "0:35",
   "who": "Seller",
   "text": "साल का ₹1,00,000 और सिर्फ 5 साल तक भरना है।"
  },
  {
   "id": 13,
   "time": "0:39",
   "who": "Seller",
   "text": "ऊपर से अगर आपको कुछ हो गया तो family को ₹10,00,000 मिलेंगे।"
  },
  {
   "id": 14,
   "time": "0:43",
   "who": "Seller",
   "text": "और इसके साथ free health cover भी है।"
  },
  {
   "id": 15,
   "time": "0:45",
   "who": "Seller",
   "text": "hospital का खर्चा भी इसी में आ जाता है।"
  },
  {
   "id": 16,
   "time": "0:48",
   "who": "Buyer",
   "text": "कोई charges वगैरह तो नहीं कटते?"
  },
  {
   "id": 17,
   "time": "0:51",
   "who": "Seller",
   "text": "नहीं madam, इसमें कोई charges नहीं हैं।"
  },
  {
   "id": 18,
   "time": "0:54",
   "who": "Seller",
   "text": "और पसंद ना आए तो 30 दिन के अंदर policy वापस कर सकती हैं।"
  },
  {
   "id": 19,
   "time": "0:58",
   "who": "Seller",
   "text": "Market अच्छा रहा तो थोड़ा bonus भी मिल सकता है।"
  },
  {
   "id": 20,
   "time": "1:01",
   "who": "Buyer",
   "text": "ठीक है बेटा, फिर form दे दीजिए।"
  }
 ],
 "figures": {
  "premium": "₹1,00,000",
  "premiumYears": 5,
  "termYears": 15,
  "paid": "₹5,00,000",
  "back": "₹5,25,000",
  "rate": "0.38",
  "told": "12"
 },
 "complaint": "To: The Grievance Officer, Gulmohar Bank\nCopy to: The Grievance Officer, Amaltas Life\nDate: [date]\n\nSubject: Complaint about how the Amaltas Life Nischay Savings Plan was sold to me\nPolicy number: [policy number]\n\nI am Savitri Sharma. I was offered this policy at your bank. What I was told in the sales conversation does not match the policy document. I have a recording of the conversation and a copy of the policy.\n\n1. At 0:09 in the recording I was told: “Madam, FD से अच्छा एक plan है हमारे पास, Amaltas Life का। यह बिल्कुल FD जैसा ही है।”\n   The policy says (page 1, clause 1, Nature of this product): “This is a non-linked, participating life insurance policy. It is not a fixed deposit or any other bank deposit, and it is not covered by deposit insurance. The bank acts only as a distributor.”\n\n2. At 0:16 in the recording I was told: “इसमें आपको 12% guaranteed return मिलेगा, हर साल।”\n   The guaranteed amounts in the policy work out to about 0.38% a year. Bonuses are not guaranteed.\n\n3. At 0:28 in the recording I was told: “कोई tension नहीं, आप जब चाहें पूरा पैसा निकाल सकती हैं।”\n   The policy says (page 1, clauses 6 and 7): “The policy acquires a surrender value only after two full years' premiums have been paid. No amount is payable on withdrawal before that date.” “The surrender value may be substantially lower than the total premiums paid, particularly in the early policy years.”\n\n4. At 0:51 in the recording I was told: “नहीं madam, इसमें कोई charges नहीं हैं।”\n   The policy says (page 2, clause 9, Charges): “A policy administration charge of Rs. 1,200 per year, and applicable taxes, are deducted under this policy.”\n\nI ask you to:\n(a) check the recording and the policy, and tell me your finding in writing;\n(b) if you find the policy was mis-sold, cancel the sale, refund the amount I paid and compensate any loss as your approved policy provides.\n\nRules I refer to: Reserve Bank of India (Commercial Banks - Responsible Business Conduct) Second Amendment Directions, 2026 (RBI/2026-27/115), paragraphs 4(20A), 85N(9), 85N(10) and 85Z. They take effect on 1 January 2027, so they may not cover an earlier sale.\n\nYours faithfully,\nSavitri Sharma\n[address and phone number]",
 "rules": {
  "name": "Reserve Bank of India (Commercial Banks - Responsible Business Conduct) Second Amendment Directions, 2026 (RBI/2026-27/115)",
  "paragraphs": "4(20A), 85N(9), 85N(10) and 85Z",
  "starts": "1 January 2027",
  "url": "https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=13485&Mode=0"
 },
 "files": {
  "pitch.mp3": "4e44e23f7bdfe7e38f47aa397cd523eafa17f839eb957566383846cca9ad1b39",
  "policy.pdf": "dd0e3707943f12a2b316142eb367530882c5c7678879ee2cb9bd2068434b667c"
 }
};
