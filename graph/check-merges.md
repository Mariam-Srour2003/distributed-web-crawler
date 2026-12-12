# Check of the resolver's merges

The resolver joined nodes by three rules, with no model
(`crawler/graph/resolve.py`, decision D-110):

- `same_name`: two seed nodes of one type with the same name in the same
  place. The second is folded into the first.
- `same_listing`: two pages of one site that are one listing (Phase 1's
  variant group): its English and Arabic pages, or one reference under
  two addresses. Folded into the English page with the lowest id.
- `same_property`: listings of different sites in the same locality with
  the same property type, area and monthly price. They stay two nodes,
  joined by a `SAME_PROPERTY_AS` edge.

140 merges are active: same_name 18, same_listing 106, same_property 16.
Groups of `same_property` left alone because one site had two listings
with the same values: 1.

Below are 20 of them. They were not picked by hand: every merge has
a hash of its rule and of the two nodes it joins, and these are the
first 20 in the order of that hash. The rule was written down before
any merge was looked at.

For each, open the two links and put an `x` in one box: **right** if the
two are one thing, **wrong** if they are two. A merge marked wrong is
undone with `crawler graph unmerge <number>` and is never made again.

Marks: 18 right, 2 wrong, 0 not marked (2026-12-10: checked with a
helper, the marks read and approved by Mariam; the two wrong ones and
what was done about them: D-118).

### merge 4: same_listing

1 of 20. one listing of confidence on two pages: documents 13525 (en) and 13529 (en) share the variant group 'confidence:#OJ132577'

- **Kept:** confidence 13525 (en): Ground floor office/ZALKA/زلقا/Prime location ! REF#OJ132577 ! in Zalka, Metn
  commercial; 90 m²; 800 USD per month (800 a month); reference #OJ132577
  <https://confidencerealestate.com/property/39014>
- **Joined to it:** confidence 13529 (en): Ground floor office/ZALKA/زلقا/Prime location ! REF#OJ132577 ! in Zalka, Metn
  commercial; 90 m²; 800 USD per month (800 a month); reference #OJ132577
  <https://confidencerealestate.com/property/39012>

Check: [x] right   [ ] wrong   Note:

### merge 115: same_property

2 of 20. isold 526 and pbm 1263: both of type office in Mansourieh, 60 m², 500 a month

- **Kept:** isold 526 (en): Office with a mountain view for rent in Mansourieh, Metn in Mansourieh, Metn
  office; 60 m²; 500 USD per month (500 a month); reference SK26.O.8
  <https://www.isoldrealestate.com/real-estate/property/53549-office-for-rent-mansourieh>
- **Joined to it:** pbm 1263 (en): Office for rent in Mansourieh-Mkalles-Daychounieh in Mansourieh, Metn
  office; 60 m²; 6000 USD per year (500 a month); reference 11029372
  <https://pbm-leb.com/en/property/85612011>

Check: [x] right   [ ] wrong   Note: Both say 60 m2, 2 rooms, kitchenette, bathroom, 6,000 a year.

### merge 61: same_listing

3 of 20. one listing of pbm on two pages: documents 275 (en) and 633 (ar) share the variant group 'pbm:11030824'

- **Kept:** pbm 275 (en): Apartment for rent in Beirut , Gemmayze in Gemmayze, Beirut
  apartment; 155 m²; 24000 USD per year (2000 a month); reference 11030824
  <https://pbm-leb.com/en/property/87016757>
- **Joined to it:** pbm 633 (ar): شقَة for rent إفي بيروت , Gemmayze in Gemmayze, Beirut
  apartment; 155 m²; 24000 USD per year (2000 a month); reference 11030824
  <https://pbm-leb.com/ar/property/87016757>

Check: [x] right   [ ] wrong   Note:

### merge 3: same_listing

4 of 20. one listing of confidence on two pages: documents 13525 (en) and 13527 (en) share the variant group 'confidence:#OJ132577'

- **Kept:** confidence 13525 (en): Ground floor office/ZALKA/زلقا/Prime location ! REF#OJ132577 ! in Zalka, Metn
  commercial; 90 m²; 800 USD per month (800 a month); reference #OJ132577
  <https://confidencerealestate.com/property/39014>
- **Joined to it:** confidence 13527 (en): Ground floor office/ZALKA/زلقا/Prime location ! REF#OJ132577 ! in Zalka, Metn
  commercial; 90 m²; 800 USD per month (800 a month); reference #OJ132577
  <https://confidencerealestate.com/property/39013>

Check: [x] right   [ ] wrong   Note:

### merge 7: same_listing

5 of 20. one listing of pbm on two pages: documents 238 (en) and 538 (ar) share the variant group 'pbm:11000472'

- **Kept:** pbm 238 (en): Business for rent in Hazmieh in Hazmieh, Baabda
  commercial; 160 m²; 14400 USD per year (1200 a month); reference 11000472
  <https://pbm-leb.com/en/property/5105795>
- **Joined to it:** pbm 538 (ar): تجارة for rent إفي الحازمية in Hazmieh, Baabda
  commercial; 160 m²; 14400 USD per year (1200 a month); reference 11000472
  <https://pbm-leb.com/ar/property/5105795>

Check: [x] right   [ ] wrong   Note:

### merge 1: same_listing

6 of 20. one listing of confidence on two pages: documents 4966 (en) and 4970 (en) share the variant group 'confidence:#AU140303'

- **Kept:** confidence 4966 (en): RENT/24/7 ELECTRICITY AND WATER/PRIME LOCATION/Corniche Mazraa,BEIRUT/ كورنيش المزرعة/ REF#AU140303 ! in Mazraa, Beirut
  apartment; 110 m²; 1 bedrooms; 1000 USD per month (1000 a month); reference #AU140303
  <https://confidencerealestate.com/property/48736>
- **Joined to it:** confidence 4970 (en): RENTAL/FULLY EQUIPPED/Corniche Mazraa,BEIRUT/PRIME LOCATION/كورنيش المزرعة/ REF#AU140303 ! in Mazraa, Beirut
  apartment; 110 m²; 1 bedrooms; 1000 USD per month (1000 a month); reference #AU140303
  <https://confidencerealestate.com/property/48734>

Check: [x] right   [ ] wrong   Note:

### merge 100: same_listing

7 of 20. one listing of pbm on two pages: documents 198 (en) and 224 (ar) share the variant group 'pbm:11031199'

- **Kept:** pbm 198 (en): Business for rent in Beirut , Down Town in Down Town, Beirut
  commercial; 225 m²; 50000 USD per year (4166.67 a month); reference 11031199
  <https://pbm-leb.com/en/property/87272318>
- **Joined to it:** pbm 224 (ar): تجارة for rent إفي بيروت , Down Town in Down Town, Beirut
  commercial; 225 m²; 50000 USD per year (4166.67 a month); reference 11031199
  <https://pbm-leb.com/ar/property/87272318>

Check: [x] right   [ ] wrong   Note:

### merge 120: same_property

8 of 20. pbm 1359 and confidence 13515: both of type apartment in Dik El Mehdi, 250 m², 1200 a month, 3 bedrooms

- **Kept:** pbm 1359 (en): Apartment for rent in Dik El Mehdi in Dik El Mehdi, Metn
  apartment; 250 m²; 3 bedrooms; 14400 USD per year (1200 a month); reference 11023357
  <https://pbm-leb.com/en/property/5094761>
- **Joined to it:** confidence 13515 (en): Terrace, 2 covered parking, Dik El Mehdi/ديك المحدي REF#KD132800 in Dik El Mehdi, Metn
  apartment; 250 m²; 3 bedrooms; 1200 USD per month (1200 a month); reference #KD132800
  <https://confidencerealestate.com/property/39241>

Check: [x] right   [ ] wrong   Note:

### merge 137: same_name

9 of 20. two Place nodes with the name 'بياضه' in the same place: 'Bayada' and 'Biyada'

- **Kept:** Place `155`: Bayada / البياضة
- **Joined to it:** Place `354`: Biyada / البياضة

Check: [x] right   [ ] wrong   Note:

### merge 127: same_name

10 of 20. two Place nodes with the name 'زهره الاحسان' in the same place: 'Zahrat al Ihsan' and 'Zahret el ihsan'

- **Kept:** Place `185`: Zahrat al Ihsan / زهرة الإحسان
- **Joined to it:** Place `256`: Zahret el ihsan / زهرة الإحسان

Check: [x] right   [ ] wrong   Note:

### merge 108: same_property

11 of 20. isold 1557 and confidence 4938: both of type apartment in Achrafieh, 300 m², 2000 a month, 3 bedrooms

- **Kept:** isold 1557 (en): Furnished apartment for rent in Achrafieh, Beirut in Achrafieh, Beirut
  apartment; 300 m²; 3 bedrooms; 2000 USD per month (2000 a month); reference SB22.A.1005
  <https://www.isoldrealestate.com/real-estate/property/45292-apartment-for-rent-achrafieh>
- **Joined to it:** confidence 4938 (en): RENTAL/Prime location/Duplex apartment/1 min from Sassine Square/ACHRAFIEH-BEIRUT/اشرفيه/REF#RE140515 in Achrafieh, Beirut
  apartment; 300 m²; 3 bedrooms; 2000 USD per month (2000 a month); reference #RE140515
  <https://confidencerealestate.com/property/48968>

Check: [ ] right   [x] wrong   Note: Two flats. iSOLD: a traditional flat, 3 bedrooms (1 master), 4 bathrooms, furnished. Confidence: a duplex with 3 master bedrooms and 5 bathrooms.

### merge 37: same_listing

12 of 20. one listing of pbm on two pages: documents 599 (en) and 812 (ar) share the variant group 'pbm:11006682'

- **Kept:** pbm 599 (en): Office for rent in Beirut , Hamra in Hamra, Beirut
  office; 130 m²; 24000 USD per year (2000 a month); reference 11006682
  <https://pbm-leb.com/en/property/5106015>
- **Joined to it:** pbm 812 (ar): مكتب for rent إفي بيروت , Hamra in Hamra, Beirut
  office; 130 m²; 24000 USD per year (2000 a month); reference 11006682
  <https://pbm-leb.com/ar/property/5106015>

Check: [x] right   [ ] wrong   Note:

### merge 109: same_property

13 of 20. isold 191 and confidence 13171: both of type apartment in Jbeil Town, 60 m², 600 a month, 1 bedrooms

- **Kept:** isold 191 (en): Apartment with a pool for rent in Jbeil Town, Jbeil in Jbeil Town, Jbeil
  apartment; 60 m²; 1 bedrooms; 600 USD per month (600 a month); reference EK53.A.6
  <https://www.isoldrealestate.com/real-estate/property/53588-apartment-for-rent-jbeil-town>
- **Joined to it:** confidence 13171 (en): Quiet neighborhood just 2 minutes from the highway/jbeil/جبيل/ REF#MG138760 in Jbeil Town, Jbeil
  apartment; 60 m²; 1 bedrooms; 600 USD per month (600 a month); reference #MG138760
  <https://confidencerealestate.com/property/45896>

Check: [ ] right   [x] wrong   Note: Two flats. iSOLD: a furnished studio in Blat near LAU with pool and gym. Confidence: a flat in Jbeil with a sea-view balcony, no pool, no LAU.

### merge 95: same_listing

14 of 20. one listing of pbm on two pages: documents 516 (en) and 731 (ar) share the variant group 'pbm:11031173'

- **Kept:** pbm 516 (en): Warehouse for rent in Antelias in Antelias, Metn
  warehouse; 1300 m²; 117000 USD per year (9750 a month); reference 11031173
  <https://pbm-leb.com/en/property/87259463>
- **Joined to it:** pbm 731 (ar): مستودع for rent إفي انطلياس in Antelias, Metn
  warehouse; 1300 m²; 36000 USD per year (3000 a month); reference 11031173
  <https://pbm-leb.com/ar/property/87259463>

Check: [x] right   [ ] wrong   Note: One listing, but its English page says US$117,000 a year and its Arabic page US$36,000: a data issue to list.

### merge 118: same_property

15 of 20. pbm 983 and isold 1401: both of type office in Clemenceau, 220 m², 1500 a month

- **Kept:** pbm 983 (en): Office for rent in Beirut , Clemenceau in Clemenceau, Beirut
  office; 220 m²; 18000 USD per year (1500 a month); reference 11011744
  <https://pbm-leb.com/en/property/5082747>
- **Joined to it:** isold 1401 (en): Office for sale in Clemenceau, Beirut in Clemenceau, Beirut
  office; 220 m²; 1500 USD per month (1500 a month); reference MB60.O.1
  <https://www.isoldrealestate.com/real-estate/property/49533-office-for-sale-clemenceau>

Check: [x] right   [ ] wrong   Note: Same size; iSOLD writes 18,000 per year, as PBM does.

### merge 116: same_property

16 of 20. isold 533 and confidence 13566: both of type apartment in Jnah, 250 m², 1800 a month, 3 bedrooms

- **Kept:** isold 533 (en): Apartment for sale in Jnah, Beirut in Jnah, Beirut
  apartment; 250 m²; 3 bedrooms; 1800 USD per month (1800 a month); reference HF51.A.3
  <https://www.isoldrealestate.com/real-estate/property/53479-apartment-for-sale-jnah>
- **Joined to it:** confidence 13566 (en): 2 parking, balcony, Ac, Electricity 24/24, jnah/الجناح REF#HU131561 in Jnah, Beirut
  apartment; 250 m²; 3 bedrooms; 1800 USD per month (1800 a month); reference #HU131561
  <https://confidencerealestate.com/property/37898>

Check: [x] right   [ ] wrong   Note:

### merge 76: same_listing

17 of 20. one listing of pbm on two pages: documents 251 (en) and 696 (ar) share the variant group 'pbm:11031042'

- **Kept:** pbm 251 (en): Apartment for rent in Beirut , Marfaa in Marfaa, Beirut
  apartment; 500 m²; 4 bedrooms; 3.2e+06 USD per unknown; reference 11031042
  <https://pbm-leb.com/en/property/87174418>
- **Joined to it:** pbm 696 (ar): شقَة for rent إفي بيروت , Marfaa in Marfaa, Beirut
  apartment; 500 m²; 4 bedrooms; 3.2e+06 USD per unknown; reference 11031042
  <https://pbm-leb.com/ar/property/87174418>

Check: [x] right   [ ] wrong   Note: One listing. The price 3.2e+06 USD with an unknown period is a sale price on a rental page: a data issue to list.

### merge 52: same_listing

18 of 20. one listing of pbm on two pages: documents 661 (en) and 895 (ar) share the variant group 'pbm:11030511'

- **Kept:** pbm 661 (en): Apartment for rent in Beirut , Abdel Wahab in Abdel Wahab, Beirut
  apartment; 300 m²; 5 bedrooms; 30000 USD per year (2500 a month); reference 11030511
  <https://pbm-leb.com/en/property/86732665>
- **Joined to it:** pbm 895 (ar): شقَة for rent إفي بيروت , Abdel Wahab in Abdel Wahab, Beirut
  apartment; 300 m²; 5 bedrooms; 30000 USD per year (2500 a month); reference 11030511
  <https://pbm-leb.com/ar/property/86732665>

Check: [x] right   [ ] wrong   Note:

### merge 48: same_listing

19 of 20. one listing of pbm on two pages: documents 617 (en) and 868 (ar) share the variant group 'pbm:11007962'

- **Kept:** pbm 617 (en): Office for rent in Beirut , Bechara el Khoury in Bechara el Khoury, Beirut
  office; 60 m²; 7500 USD per year (625 a month); reference 11007962
  <https://pbm-leb.com/en/property/5105340>
- **Joined to it:** pbm 868 (ar): مكتب for rent إفي بيروت , Bechara el Khoury in Bechara el Khoury, Beirut
  office; 60 m²; 7500 USD per year (625 a month); reference 11007962
  <https://pbm-leb.com/ar/property/5105340>

Check: [x] right   [ ] wrong   Note:

### merge 119: same_property

20 of 20. pbm 1359 and isold 2146: both of type apartment in Dik El Mehdi, 250 m², 1200 a month, 3 bedrooms

- **Kept:** pbm 1359 (en): Apartment for rent in Dik El Mehdi in Dik El Mehdi, Metn
  apartment; 250 m²; 3 bedrooms; 14400 USD per year (1200 a month); reference 11023357
  <https://pbm-leb.com/en/property/5094761>
- **Joined to it:** isold 2146 (en): Apartment with a terrace for rent in Dik El Mehdi, Metn in Dik El Mehdi, Metn
  apartment; 250 m²; 3 bedrooms; 1200 USD per month (1200 a month); reference NE15.A.507
  <https://www.isoldrealestate.com/real-estate/property/47050-apartment-for-rent-dik-el-mehdi>

Check: [x] right   [ ] wrong   Note:
