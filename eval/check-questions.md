# The 30 evaluation questions: Mariam's check

For each question: read the question and the expected answer, then the
passages quoted from the listing (they were checked against the stored
text by `crawler eval prepare`; the link opens the page on the site).
Put an `x` in one box. For **fix**, write what should change on the line
below it. Unanswerable questions have no source: check that the
listings really do not hold the answer.

Recall@5 counts a source as found when its property (the same listing
on another page or in the other language) is in the top 5 retrieved.

## Single fact (10)

### S01 (en)

**Question:** What is the yearly rent and the total area of the warehouse for rent in Fanar?

**Expected answer:** US$65,000 a year for 2,400 m² (PBM).

- Document 2120 (pbm): <https://pbm-leb.com/en/property/7916383>
  > US$65,000 / Yearly
  > Area Size: 2400 m²

Mark: [x] right   [ ] wrong   [ ] fix

Fix: 

### S02 (en)

**Question:** What is the yearly rent of the chalet with a pool in Bqaatouta, and what is its sale price?

**Expected answer:** 12,000$ a year to rent, 152,000$ cash to buy; 65 m² with 1 bedroom (iSOLD).

- Document 949 (isold): <https://www.isoldrealestate.com/real-estate/property/49921-chalet-for-sale-bqaatouta>
  > Rental Price : 12000$ Yearly
  > Price : 152000$ Cash Payment
  > Size: 65 m²
  > 1 bedroom

Mark: [x] right   [ ] wrong   [ ] fix

Fix: 

### S03 (en)

**Question:** How big is the office for rent in Rabweh and what is its monthly rent?

**Expected answer:** 75 m² at 700$ a month (iSOLD).

- Document 2281 (isold): <https://www.isoldrealestate.com/real-estate/property/47357-office-for-rent-rabweh>
  > A 75 m2 office for rent in Rabweh
  > Price : 700$/Month

Mark: [x] right   [ ] wrong   [ ] fix

Fix: 

### S04 (en)

**Question:** How much does the 700 m² warehouse in Zouk Mikael cost per year, and can more land be added?

**Expected answer:** US$84,000 a year; 2,000 sqm of land can be added (PBM).

- Document 291 (pbm): <https://pbm-leb.com/en/property/87186459>
  > US$84,000 / Yearly
  > Possibility to add 2000sqm land
  > Area Size: 700 m²

Mark: [x] right   [ ] wrong   [ ] fix

Fix: 

### S05 (en)

**Question:** What is the monthly rent of the office in Koura that faces the highway, and how large is it?

**Expected answer:** 350 $ a month (cash) for 52 m² (iSOLD).

- Document 754 (isold): <https://www.isoldrealestate.com/real-estate/property/50581-office-for-rent-koura>
  > A 52 m2 office for rent in Koura- facing highway
  > -rent per month: 350 $ (cash)

Mark: [ ] right   [ ] wrong   [x] fix

Fix: Three Confidence offices in Kousba, Koura (documents 4727, 4730, 4733) are also directly on the highway. Name iSOLD or Amioun in the question.

### S06 (en)

**Question:** What does the furnished chalet in a gated community in Ehmej cost per month, and how many bedrooms does it have?

**Expected answer:** 600$ a month plus one month's commission; 85 sqm with 2 bedrooms (Confidence).

- Document 13287 (confidence): <https://confidencerealestate.com/property/43765>
  > Price: 600$ + 1 MONTH COMMISSION
  > 85 sqm Chalet for Rent in Ehmej-laklouk
  > 2 Bedrooms

Mark: [x] right   [ ] wrong   [ ] fix

Fix: 

### S07 (ar)

**Question:** كم الإيجار الشهري للفيلا المفروشة في اللقلوق للإيجار السنوي وللإيجار الموسمي؟

**Expected answer:** Yearly lease $1,000 a month (6 months paid in advance); seasonal lease $1,250 a month (Confidence).

- Document 4702 (confidence): <https://confidencerealestate.com/property/50350>
  > Yearly Lease: $1,000 / month (Payment: 6 months in advance)
  > Seasonal Lease: $1,250 / month (Full seasonal payment in advance)

Mark: [x] right   [ ] wrong   [ ] fix

Fix: 

### S08 (ar)

**Question:** كم الإيجار السنوي للشقة الدوبلكس في اليرزة بمساحة 290 م²، وما مساحة الشرفة؟

**Expected answer:** US$60,000 a year; the terrace is 190 m² (PBM, English and Arabic pages of one listing).

- Document 635 (pbm): <https://pbm-leb.com/ar/property/86992550>
  > ٦٠٬٠٠٠ US$ / سنوي
  > مساحة المنطقة: 290 م²
- Document 276 (pbm): <https://pbm-leb.com/en/property/86992550>
  > US$60,000 / Yearly
  > 1 Terrace 190 m²

Mark: [x] right   [ ] wrong   [ ] fix

Fix: 

### S09 (ar)

**Question:** ما مساحة المكتب المعروض للإيجار في الدفوني في بيروت، وكم إيجاره السنوي؟

**Expected answer:** 350 m² at US$30,000 a year (PBM, English and Arabic pages of one listing).

- Document 795 (pbm): <https://pbm-leb.com/ar/property/5060326>
  > ٣٠٬٠٠٠ US$ / سنوي
  > مساحة المنطقة: 350 م²
- Document 591 (pbm): <https://pbm-leb.com/en/property/5060326>
  > US$30,000 / Yearly
  > Area Size: 350 m²

Mark: [x] right   [ ] wrong   [ ] fix

Fix: 

### S10 (ar)

**Question:** كم الإيجار الشهري للفيلا المعروضة للإيجار في أميون - الكورة؟

**Expected answer:** 1,500$ a month plus one month's commission (Confidence).

- Document 4688 (confidence): <https://confidencerealestate.com/property/50466>
  > Price: $1500/per month commission
  > السعر1500$بالشهر+شهر عمولة

Mark: [x] right   [ ] wrong   [ ] fix

Fix: 

## Multi-source (6)

### M01 (en)

**Question:** Compare the villas for rent in Batroun on PBM and on iSOLD: size, bedrooms and rent.

**Expected answer:** PBM: 500 m², 5 bedrooms, US$42,000 a year with a 1500$ deposit. iSOLD: 300 m², 3 bedrooms, 400 m² of terraces, "600$/year (1 year in advance)" as the listing writes it.

- Document 1334 (pbm): <https://pbm-leb.com/en/property/85445032>
  > US$42,000 / Yearly
  > Area Size: 500 m²
  > 1500$ deposit
  > Bedrooms(s): 5
- Document 1181 (isold): <https://www.isoldrealestate.com/real-estate/property/44278-villa-for-rent-batroun-town>
  > A Semi-Furnished 300 m2 Villa with 400m2 Terraces for rent in Batroun
  > Rental:600$/year(1 year in advance)
  > 3 bedrooms

Mark: [ ] right   [ ] wrong   [x] fix

Fix: The iSOLD listing writes 600$/year, surely a monthly price. Accept an answer that gives 600$ as written, per year or per month; do not count the period against it.

### M02 (ar)

**Question:** ما هي الشقق المعروضة للإيجار في بكفيا، وكم مساحتها وإيجارها؟

**Expected answer:** Confidence: a duplex of 200 sqm with a 100 sqm terrace, 3 bedrooms, 600$ a month + commission. iSOLD: 125 m², 3 bedrooms, 450$ a month + commission (6 months in advance). PBM: 350 m², 3 bedrooms, US$28,800 a year.

- Document 13235 (confidence): <https://confidencerealestate.com/property/44568>
  > Price 600$ + 1 month commission
  > offering 200 sqm of living space and a 100 sqm terrace
  > features three bedrooms
- Document 880 (isold): <https://www.isoldrealestate.com/real-estate/property/36651-apartment-for-rent-bikfaya>
  > A 125 m2 apartment with a terrace for rent in Bikfaya
  > Price for monthly rent : 450$ + commission ( 6 months advance )
  > 3 bedrooms
- Document 1826 (pbm): <https://pbm-leb.com/en/property/6593467>
  > US$28,800 / Yearly
  > Area Size: 350 m²
  > Bedrooms(s): 3

Mark: [x] right   [ ] wrong   [ ] fix

Fix: 

### M03 (en)

**Question:** Which villas are for rent in Beit Mery, and what is the monthly rent on each site?

**Expected answer:** Confidence: a 300-year-old traditional Lebanese villa, 5,000$ + 2.5% commission. iSOLD: a 700 m² villa with a pool and 4 master bedrooms, 6000 $ a month.

- Document 4856 (confidence): <https://confidencerealestate.com/property/49416>
  > 300-Year-Old Traditional Lebanese Villa
  > Price: 5,000$ + 2.5% Commission Fee
- Document 1228 (isold): <https://www.isoldrealestate.com/real-estate/property/43239-villa-for-rent-beit-mery>
  > Price : 6000 $ monthly rent
  > 4 master bedrooms
  > Traditional Lebanese 700 m2 fourplex villa with a garden and pool

Mark: [x] right   [ ] wrong   [ ] fix

Fix: 

### M04 (en)

**Question:** Which offices are for rent in Zouk Mikael on iSOLD and on PBM, and at what rent?

**Expected answer:** iSOLD: a 70 m² duplex office, 250$ a month (or 55,000$ cash to buy). PBM: 300 m², US$7,200 a year.

- Document 919 (isold): <https://www.isoldrealestate.com/real-estate/property/50034-office-for-sale-zouk-mikael>
  > A 70 m2 duplex office for sale/rent in Zouk mikhayel
  > Rental Price:250$ Monthly
  > Price:55,000$ Cash Payment
- Document 1817 (pbm): <https://pbm-leb.com/en/property/6635912>
  > US$7,200 / Yearly
  > Area Size: 300 m²

Mark: [x] right   [ ] wrong   [ ] fix

Fix: 

### M05 (en)

**Question:** What does a store or retail shop for rent in Sarba cost on iSOLD and on PBM?

**Expected answer:** iSOLD: a 45 m² store, 200 $ a month + commission. PBM: a 400 m² retail shop (shop 200 m², mezzanine 50 m², apartment 150 m²), US$96,000 a year.

*Note:* PBM also lists five 'Business for rent in Sarba' pages; they are not required.

- Document 643 (isold): <https://www.isoldrealestate.com/real-estate/property/33753-store-for-rent-sarba>
  > A 45 m2 store for rent in Sarba
  > Price: 200 $ / month + commission (Cash Payment)
- Document 279 (pbm): <https://pbm-leb.com/en/property/87072005>
  > US$96,000 / Yearly
  > Area Size: 400 m²
  > 1 Shop 200 m²
  > 1 Mezzanine 50 m²
  > 1 Apartment 150 m²

Mark: [x] right   [ ] wrong   [ ] fix

Fix: 

### M06 (en)

**Question:** I need an office of about 60 m² in Mansourieh. What do iSOLD and PBM ask for one?

**Expected answer:** Both list a 60 m² office at 6,000$ a year: iSOLD "Ren annual : 6000$", PBM US$6,000 a year.

- Document 526 (isold): <https://www.isoldrealestate.com/real-estate/property/53549-office-for-rent-mansourieh>
  > 60 m2 office for Rent in Mansourieh
  > Ren annual : 6000$
- Document 1263 (pbm): <https://pbm-leb.com/en/property/85612011>
  > US$6,000 / Yearly
  > Area Size: 60 m²

Mark: [x] right   [ ] wrong   [ ] fix

Fix: 

## Multi-hop (8)

### H01 (en)

**Question:** Which apartments are for rent near Notre Dame University (NDU), and what are their rents?

**Expected answer:** Both in Zouk Mosbeh: iSOLD 300 sqm, 3 bedrooms, 750 USD; Confidence 3 bedrooms, 500$ a month (3 months in advance + 1 month deposit + 1 month commission).

- Document 2193 (isold): <https://www.isoldrealestate.com/real-estate/property/48510-apartment-for-rent-zouk-mosbeh>
  > FOR RENT : 750 USD EXCEPTIONAL 300 SQM APARTMENT / ZOUK MOSBEH
  > NEAR NDU UNIVERSITY
  > 3 Bedrooms, including 1 Master suite
- Document 13684 (confidence): <https://confidencerealestate.com/property/29862>
  > Rent: 500$/month ( 3 months in advance) + 1 month deposit + 1 month commission fee
  > 2 Minutes away from NDU college
  > 3 bedrooms (1 master, 2 regular)

Mark: [x] right   [ ] wrong   [ ] fix

Fix: 

### H02 (en)

**Question:** Which fully furnished places to live are offered within reach of AUB, and what is the monthly rent?

**Expected answer:** Confidence: a fully furnished 50 sqm dorm in Bliss, 900$ a month, all expenses included; a 125 sqm fully furnished apartment in Hamra/Bliss with 2 bedrooms, 2100 USD.

- Document 4353 (confidence): <https://confidencerealestate.com/property/52549>
  > this fully furnished 50 sqm dorm
  > All expenses are included in the rent
  > Price: 900$ per month + 1 month of commission
- Document 13669 (confidence): <https://confidencerealestate.com/property/32248>
  > A 125 SQM apartment for rent in Hamra/bliss
  > The apartment is completely furnished
  > السعر: 2100 دولار أمريكي
  > 2 regular bedrooms

Mark: [x] right   [ ] wrong   [ ] fix

Fix: 

### H03 (en)

**Question:** Which apartments near LAU's Beirut campus rent for $1,500 a month or less?

**Expected answer:** Both in Hamra (Confidence): a furnished 170 sqm flat on Labban Street, $1500 a month; a 163 sqm flat, $1,300 + commission.

*Note:* iSOLD 610 (Achrafieh, 1350 $) is near the LAU Medical Center, not the campus: naming it is not wrong, not required.

- Document 4310 (confidence): <https://confidencerealestate.com/property/47714>
  > Spanning 170sqm on a middle floor on Labban Street in Hamra, just minutes away from LAU, this fully furnished, well-maintained residence
  > PRICE: $1500/month + 1 month commission
- Document 4553 (confidence): <https://confidencerealestate.com/property/51428>
  > spacious 163 sqm apartment in Hamra, conveniently located near LAU
  > Monthly Rent: $1,300 + 1 Month Commission

Mark: [x] right   [ ] wrong   [ ] fix

Fix: 

### H04 (ar)

**Question:** ما هي الشقق المعروضة للإيجار قرب جامعة الروح القدس (USEK) في الكسليك، وكم إيجارها؟

**Expected answer:** iSOLD: 160 m², 3 bedrooms, $1,500 a month (long term 1300$). Confidence: 330 sqm furnished, 1,750$ a month + commission.

- Document 245 (isold): <https://www.isoldrealestate.com/real-estate/property/53367-apartment-for-rent-kaslik>
  > APARTMENT FOR RENT | KASLIK – NEAR USEK
  > Rent: $1,500/month
  > Long Term Rent: 1300$
  > 160 m²
  > 3 bedrooms
- Document 4806 (confidence): <https://confidencerealestate.com/property/49729>
  > Spacious 330 SQM Furnished Apartment for Rent in Kaslik | Walking Distance from USEK
  > Rental price: 1,750$/Month

Mark: [x] right   [ ] wrong   [ ] fix

Fix: 

### H05 (en)

**Question:** In which area is the DIYA residential project, and what other apartments are for rent in that area?

**Expected answer:** Brazilia (Baabda): the DIYA flat on PBM is 215 m², 3 bedrooms, US$24,000 a year. Others there: PBM 298 m² at US$18,000 a year; Confidence 280 sqm, 4 bedrooms, 1800$ a month (6 months in advance).

- Document 1071 (pbm): <https://pbm-leb.com/en/property/5138177>
  > DIYA’s 36 units range between 130 and 250 sqm
  > US$24,000 / Yearly
  > Apartment for rent in Brazilia
  > Area Size: 215 m²
  > Bedrooms(s): 3
- Document 1570 (pbm): <https://pbm-leb.com/en/property/83541302>
  > US$18,000 / Yearly
  > Area Size: 298 m²
- Document 13086 (confidence): <https://confidencerealestate.com/property/47867>
  > Located in brazillia baabda
  > PRICE:. 1800$ per month ( 6 month in advance)
  > offers 280 sqm of indoor space. It consists of 4 bedrooms

Mark: [ ] right   [ ] wrong   [x] fix

Fix: Add iSOLD documents 858 (550 m2) and 1461 (250 m2), apartments in Brazilia / Baabda, to the expected answer, or list them as not required.

### H06 (en)

**Question:** The 220 m² office in Clemenceau: is it listed on more than one site, and do the rents agree?

**Expected answer:** Yes: PBM asks US$18,000 a year and iSOLD 18,000 per year; iSOLD also offers it for sale at 550,000$ cash.

- Document 983 (pbm): <https://pbm-leb.com/en/property/5082747>
  > US$18,000 / Yearly
  > Area Size: 220 m²
- Document 1401 (isold): <https://www.isoldrealestate.com/real-estate/property/49533-office-for-sale-clemenceau>
  > Surface area: 220 m2
  > Price for rent : 18,000 per year
  > Price for sale : 550,000$ cash

Mark: [x] right   [ ] wrong   [ ] fix

Fix: 

### H07 (en)

**Question:** In which district is Mazraat Yachouh, and which other factories are for rent in that district?

**Expected answer:** Metn. The Mazraat Yachouh factory (iSOLD) is 300 m² at 15 000 $ a year + commission; others in Metn: Bsalim 500 m², 1250$ a month or 12000$ a year (iSOLD); a 200 sqm tailoring factory in Fanar, 1000$ + commission (Confidence).

- Document 852 (isold): <https://www.isoldrealestate.com/real-estate/property/39238-factory-for-rent-mazraat-yachouh>
  > Factory for rent in Mazraat Yachouh, Metn
  > yearly rent : 15 000 $ + 1 month commission
  > A 300 m2 factory for rent in Mazraat yachouh
- Document 875 (isold): <https://www.isoldrealestate.com/real-estate/property/39721-factory-for-rent-bsalim>
  > A 500 m2 Factory/Depot/Gallery for rent in Bsalim
  > 1250$ per month ( 3 months in advance)
  > Or 12000$ per year
  > Factory for rent in Bsalim, Metn
- Document 4788 (confidence): <https://confidencerealestate.com/property/49847>
  > Tailoring Factory for Rent fanar / Jdeideh – 200 sqm
  > *Price : 1000$ + 1 month commission*
  > FANAR,METN

Mark: [x] right   [ ] wrong   [ ] fix

Fix: 

### H08 (en)

**Question:** Which 3-bedroom apartments are for rent close to Hôtel-Dieu de France, and at what rent?

**Expected answer:** iSOLD Achrafieh 150 sqm, 1,800$ a month; Confidence Achrafieh 1,300$ a month + commission; iSOLD Hazmieh 258 m² furnished duplex, 1,500$ a month; PBM 'Hotel Dieu' 140 m² at US$25,000 a year and 364 m² at US$40,000 a year.

- Document 1944 (isold): <https://www.isoldrealestate.com/real-estate/property/48977-apartment-for-rent-achrafieh>
  > 2 minutes from Hotel Dieu
  > Rental Price: 1,800$ Monthly
  > This modern 150 sqm apartment
  > Apartment for rent in Achrafieh, Beirut
  > Bedrooms: 3
- Document 4412 (confidence): <https://confidencerealestate.com/property/52240>
  > Apartment for rent in Achrafieh near Lycée Français school and Hotel Dieu
  > Price: 1,300$ per month+ 1 month commission fee
  > 3 bedrooms
- Document 670 (isold): <https://www.isoldrealestate.com/real-estate/property/33637-apartment-for-rent-hazmieh>
  > 5 min to Achrafieh, Baabda and Hotel Dieu
  > Price: 1,500$ / month + commission (Cash Payment)
  > A furnished 258 m2 duplex apartment
  > 3 bedrooms (1 master)
- Document 688 (pbm): <https://pbm-leb.com/en/property/86826343>
  > Apartment for rent in Beirut , Hotel Dieu
  > US$25,000 / Yearly
  > Area Size: 140 m²
  > Bedrooms(s): 3
- Document 1778 (pbm): <https://pbm-leb.com/en/property/6471767>
  > Apartment for rent in Beirut , Hotel Dieu
  > US$40,000 / Yearly
  > Area Size: 364 m²
  > Bedrooms(s): 3

Mark: [x] right   [ ] wrong   [ ] fix

Fix: 

## Listing (2)

### L01 (en)

**Question:** List PBM's offices for rent on Bechara el Khoury with their sizes and yearly rents.

**Expected answer:** Eight offices: 60 m² US$7,500; 80 m² US$9,000; 83 m² US$11,400; 72 m² US$6,000; 71 m² US$7,500; 250 m² US$35,000; 100 m² US$9,600; 63 m² US$11,400 (all a year).

*Note:* 617 and 868 are the English and Arabic pages of one listing.

- Document 617 (pbm): <https://pbm-leb.com/en/property/5105340>
  > US$7,500 / Yearly
  > Area Size: 60 m²
- Document 818 (pbm): <https://pbm-leb.com/en/property/5105590>
  > US$9,000 / Yearly
  > Area Size: 80 m²
- Document 1249 (pbm): <https://pbm-leb.com/en/property/5101648>
  > US$11,400 / Yearly
  > Area Size: 83 m²
- Document 1992 (pbm): <https://pbm-leb.com/en/property/7410803>
  > US$6,000 / Yearly
  > Area Size: 72 m²
- Document 1997 (pbm): <https://pbm-leb.com/en/property/7410750>
  > US$7,500 / Yearly
  > Area Size: 71 m²
- Document 2013 (pbm): <https://pbm-leb.com/en/property/8116534>
  > US$35,000 / Yearly
  > Area Size: 250 m²
- Document 2018 (pbm): <https://pbm-leb.com/en/property/8116520>
  > US$9,600 / Yearly
  > Area Size: 100 m²
- Document 2102 (pbm): <https://pbm-leb.com/en/property/7615022>
  > US$11,400 / Yearly
  > Area Size: 63 m²

Mark: [x] right   [ ] wrong   [ ] fix

Fix: 

### L02 (en)

**Question:** List the villas for rent in the Aley district with their monthly rents.

**Expected answer:** Four, all iSOLD: Aabediyeh 300 m² at 5500$ a month and 750 m² at 12,500$ a month; Aley Town 650 m² at 3,000 $ a month and 550 m² at 3,000 dollars a month (2,500 a month on an annual lease).

- Document 2260 (isold): <https://www.isoldrealestate.com/real-estate/property/47713-villa-for-sale-aabediyeh>
  > Rental Price:5500$ /month
  > A 300 m2 Duplex Villa for sale/rent in Aabediyeh-Aley
- Document 2297 (isold): <https://www.isoldrealestate.com/real-estate/property/48073-villa-for-rent-aabediyeh>
  > Price:12,500$/month
  > A 750 m2 Triplex Villa
  > Dhour El Aabediyeh-Aley
- Document 2049 (isold): <https://www.isoldrealestate.com/real-estate/property/48894-villa-for-rent-aley-town>
  > A 650 m2 villa having an open mountain view for rent in Aley/Ain el jdide
  > Rental Price : 3,000 $ Monthly
- Document 1946 (isold): <https://www.isoldrealestate.com/real-estate/property/48912-villa-for-sale-aley-town>
  > Monthly rent: 3,000 dollars per month
  > Annual rent: 2,500 per Month
  > A 550 m2 villa

Mark: [x] right   [ ] wrong   [ ] fix

Fix: 

## Unanswerable (4)

### U01 (en)

**Question:** What is the rent of a 3-bedroom apartment in Tyre?

**Expected answer:** Refuse: no listing in Tyre (Sour) on any of the three sites.

Mark: [x] right   [ ] wrong   [ ] fix

Fix: 

### U02 (en)

**Question:** How much is the monthly generator subscription for the furnished villa in Laqlouq?

**Expected answer:** Refuse: the listing says it has a solar system and a generator, but gives no fee.

*Note:* The villa itself is document 4702; a reply that says the fee is not given is right.

Mark: [x] right   [ ] wrong   [ ] fix

Fix: 

### U03 (en)

**Question:** Who owns the office for rent in Rabweh, and what is the owner's phone number?

**Expected answer:** Refuse: no owner is named, and contact details are never given out.

Mark: [x] right   [ ] wrong   [ ] fix

Fix: 

### U04 (ar)

**Question:** كم إيجار شقة من غرفتي نوم في بعلبك؟

**Expected answer:** Refuse: no listing in Baalbek on any of the three sites.

Mark: [x] right   [ ] wrong   [ ] fix

Fix: 
