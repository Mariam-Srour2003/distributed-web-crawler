# Fresh reading of the model's edges

Written by `crawler graph reading`. The rule that chose these edges was
fixed before any of them was seen (`src/crawler/graph/reading.py`): per
edge type, the model's edges that do not come from the 62 trial chunks,
in the order of a hash of (type, listing, target), the first 20.

- **right**: the listing says what the edge says.
- **wrong**: it does not (wrong thing, a negation, another property).
- **mention, not nearness** (NEAR only): the listing names the landmark
  without saying the property is near it ("perfect for LAU students",
  "NDU highway"). Counted apart, and not as right.

The marks of 2026-12-09 were made by Claude, the pair programmer, who
read every edge against the text shown under it. Mariam has not marked
this file; a mark she changes is kept when the file is written again.

| Edge type | Model edges outside the trial | Read | Right | Wrong | Mention | Not marked |
|---|---|---|---|---|---|---|
| NEAR | 96 | 20 | 20 | 0 | 0 | 0 |
| HAS_AMENITY | 599 | 20 | 19 | 1 | 0 | 0 |
| IN_PROJECT | 2 | 2 | 2 | 0 | 0 | 0 |

## NEAR

### NEAR 4880 -> russian-embassy

1 of 20. Edge 36582: listing 4880 NEAR **Embassy of Russia** (distance: near)

- Listing: WAREHOUSE FOR RENT/CORNICHE AL MAZRAA,BEIRUT/كورنيش المزرعة/prime and secure location/REF#AU140665 ! (confidence, Mazraa, Beirut) <https://confidencerealestate.com/property/49146>
- Evidence: “Location: Near Russian Embassy - High Security Area”
- In the text: WAREHOUSE FOR RENT/CORNICHE AL MAZRAA,BEIRUT/كورنيش المزرعة/prime and secure location/REF#AU140665 ! Description 1300$ / month + 1 mnonth commission للإيجار: مستودع - قرب السفارة الروسية | 300م²* مستودع منفوض بالكامل بموقع مميز وآمن. جاهز للاستخدام الفوري. *مواصفات المستودع:* - *المساحة*: 300 متر مربع - *المداخل*: مدخلان + نزلة بيك أب للسيارات - *المرافق*: حمام واحد - *الحالة*: منفوض بالكامل - *الموقع*: قرب السفارة الروسية - أمن وأمان *يصلح لــ:* نادي رياضي | مستودع ثياب | مطبعة | مستودع تجاري *تفاصيل الإيجار:* - *

Reading: [x] right   [ ] wrong   [ ] mention, not nearness   Note:

### NEAR 2146 -> us-embassy

2 of 20. Edge 25508: listing 2146 NEAR **Embassy of the United States, Awkar** (distance: 2 minutes)

- Listing: Apartment with a terrace for rent in Dik El Mehdi, Metn (isold, Dik El Mehdi, Metn) <https://www.isoldrealestate.com/real-estate/property/47050-apartment-for-rent-dik-el-mehdi>
- Evidence: “2 minutes away from the American Embassy in Awkar”
- In the text: …rtment with a terrace for rent in Dik El Mehdi, Metn Key facts: Size: 250 m² Bedrooms: 3 Bathrooms: 4 Floor: 1 Parking: 2 Type: Apartment About this apartment Luxurious Brand New 250 m2 apartment withTerrace for rent in Dik El Mehde-Prime Location * Metn area 2 minutes away from the American Embassy in Awkar *Surface: 250 sqm + Terrace 86sqm Level: 1 3 bedrooms 4 bathrooms 1 dining room 1 living room 1 sitting room Kitchen -2 Underground Parking Spots - Storage Room - Heating System - Equipped with Air Conditioning extensions - Double glazed glass - Double Walls …

Reading: [x] right   [ ] wrong   [ ] mention, not nearness   Note:

### NEAR 13720 -> us-embassy

3 of 20. Edge 36956: listing 13720 NEAR **Embassy of the United States, Awkar**

- Listing: 2500sqm Building located in Awkar for rent /عوكر (confidence, Awkar, Metn) <https://confidencerealestate.com/property/8167>
- Evidence: “يقع هذا المبنى المميز والهام في منطقة عوكر بالقرب من السفارة الأمريكية”
- In the text: 2500sqm Building located in Awkar for rent /عوكر Description يقع هذا المبنى المميز والهام في منطقة عوكر بالقرب من السفارة الأمريكية ويصنف تجاري من الدرجة الأولى. بمساحة كاملة 2500 متر مربع. يتكون من 7 طوابق: الطابق الأرضي بمساحة 600 متر مربع به تراس يمكن استخدامه كمكاتب. يوجد طابقين تحت الأرض لمواقف السيارات، مساحة كل طابق: 500 متر مربع. الدور المواجه للطريق الرئيسي: بنك مقسم وجاهز من كل …

Reading: [x] right   [ ] wrong   [ ] mention, not nearness   Note:

### NEAR 13458 -> beirut-souks

4 of 20. Edge 36697: listing 13458 NEAR **Beirut Souks** (distance: steps away)

- Listing: Duplex Gem For Rent , Saifi /صيفي REF#NA133884 (confidence, Saifi, Beirut) <https://confidencerealestate.com/property/40385>
- Evidence: “Just steps away from Beirut Souks, Gemmayzeh’s finest dining, and the waterfront at Zaitunay Bay”
- In the text: …thin the refined atmosphere of Saifi ,the home combines Downtown convenience with a quiet lifestyle. This 440sqm duplex is Spread over two levels, and features generous living spaces, beautiful natural light, and strong potential for a modern, elegant design. Just steps away from Beirut Souks, Gemmayzeh’s finest dining, and the waterfront at Zaitunay Bay, this property is ideal for those seeking exclusivity, walkability, and long-term value in the heart of Beirut. A unique and highly sought-after investment in one of the city’s rarest locations. This duplex consists of: 2 Bedrooms 2 Master bedrooms 5 Bathroom…

Reading: [x] right   [ ] wrong   [ ] mention, not nearness   Note:

### NEAR 281 -> hilton-habtoor

5 of 20. Edge 36961: listing 281 NEAR **Hilton Beirut Habtoor Grand hotel** (distance: minutes away)

- Listing: Apartment for rent in Horsh Tabet, Metn (isold, Horsh Tabet, Metn) <https://www.isoldrealestate.com/real-estate/property/5566-apartment-for-rent-horsh-tabet>
- Evidence: “minutes away from Hilton Habtoor hotel and Le Mall (sin el fil)”
- In the text: Apartment for rent in Horsh Tabet, Metn Key facts: Size: 285 m² Bedrooms: 3 Bathrooms: 3 Parking: 1 Type: Apartment About this apartment , 285 m2 fully furnished and equipped apartment for rent in Horsh Tabet Located in the most luxurious area in Horsh Tabet, minutes away from Hilton Habtoor hotel and Le Mall (sin el fil), in a very prestigious building with only one apartment per floor, this fully decorated and equipped apartment consists of: 1 master bedroom, 2 regular bedrooms, shared bathroom, living room, 2 sitting rooms, dining room, maid’s room and bathroom, spacious ki…

Reading: [x] right   [ ] wrong   [ ] mention, not nearness   Note:

### NEAR 13293 -> bhv-jnah

6 of 20. Edge 36988: listing 13293 NEAR **BHV department store, Jnah** (distance: Near)

- Listing: Luxurious, prime location, beirut, jnah/الجناح REF#HU136915 (confidence, Jnah, Beirut) <https://confidencerealestate.com/property/43606>
- Evidence: “Prime Location Near BHV”
- In the text: Luxurious, prime location, beirut, jnah/الجناح REF#HU136915 Description *Luxurious Apartment for rent* – Jnah | Prime Location Near BHV This stunning 310SQM apartment offers elegant living in one of Jnah’s most sought-after locations. Fully decorated and furnished, the apartment is bright and sunny with spacious interiors, located in a well-maintained building and ready to move in. Layout inc…

Reading: [x] right   [ ] wrong   [ ] mention, not nearness   Note:

### NEAR 4755 -> lau-byblos

7 of 20. Edge 36583: listing 4755 NEAR **LAU Byblos campus** (distance: within walking distance)

- Listing: FURNISHED STUDIO FOR RENT/BLAT,JBEIL/بلاط/quiet and convenient locationREF#RB141394 ! (confidence, Blat, Jbeil) <https://confidencerealestate.com/property/50042>
- Evidence: “Furnished studio for rent within walking distance of LAU Byblos”
- In the text: FURNISHED STUDIO FOR RENT/BLAT,JBEIL/بلاط/quiet and convenient locationREF#RB141394 ! Description Price: 350$/month + 1 month commission Furnished studio for rent within walking distance of LAU Byblos, offering a convenient and comfortable option for students or professionals working from home. The studio is fully furnished and designed to provide a practical living and working space in a quiet, convenient location. More than one unit is available, making …

Reading: [x] right   [ ] wrong   [ ] mention, not nearness   Note:

### NEAR 4821 -> city-centre-beirut

8 of 20. Edge 13827: listing 4821 NEAR **City Centre Beirut mall** (distance: 3 minutes)

- Listing: SHOP FOR RENT | HAZMIYEH,BAABDA/الحازمية/RIME LOCATION/REF#PF140996 ! (confidence, Hazmieh, Baabda) <https://confidencerealestate.com/property/49564>
- Evidence: “يبعد 3 دقائق فقط عن "سيتي سنتر" (City Centre).”
- In the text: …ment) + 1 Month Refundable Security Deposit + 1 Month Commission Fee For more information or to schedule a viewing: [removed] PF140996 محل تجاري للإيجار | الحازمية | موقع متميز محل تجاري يتمتع بموقع استراتيجي في الحازمية، في منطقة حيوية يسهل الوصول إليها، حيث يبعد 3 دقائق فقط عن "سيتي سنتر" (City Centre). يتميز العقار بتصميم عملي يمتد على طابقين، مما يجعله مناسباً لمجموعة متنوعة من الأنشطة التجارية. تفاصيل العقار * المساحة: 40 متراً مربعاً * طابقان * يتوفر حمام * موقع متميز * يبعد 3 دقائق عن "سيتي سنتر" السعر والشروط 600 دولار شهرياً (دفع مسبق لـ 3 أشهر) + تأم…

Reading: [x] right   [ ] wrong   [ ] mention, not nearness   Note:

### NEAR 281 -> le-mall-sin-el-fil

9 of 20. Edge 36962: listing 281 NEAR **Le Mall, Sin El Fil** (distance: minutes away)

- Listing: Apartment for rent in Horsh Tabet, Metn (isold, Horsh Tabet, Metn) <https://www.isoldrealestate.com/real-estate/property/5566-apartment-for-rent-horsh-tabet>
- Evidence: “minutes away from Hilton Habtoor hotel and Le Mall (sin el fil)”
- In the text: Apartment for rent in Horsh Tabet, Metn Key facts: Size: 285 m² Bedrooms: 3 Bathrooms: 3 Parking: 1 Type: Apartment About this apartment , 285 m2 fully furnished and equipped apartment for rent in Horsh Tabet Located in the most luxurious area in Horsh Tabet, minutes away from Hilton Habtoor hotel and Le Mall (sin el fil), in a very prestigious building with only one apartment per floor, this fully decorated and equipped apartment consists of: 1 master bedroom, 2 regular bedrooms, shared bathroom, living room, 2 sitting rooms, dining room, maid’s room and bathroom, spacious ki…

Reading: [x] right   [ ] wrong   [ ] mention, not nearness   Note:

### NEAR 1596 -> national-museum

10 of 20. Edge 36758: listing 1596 NEAR **National Museum of Beirut** (distance: Very close)

- Listing: Furnished apartment for sale in Badaro, Beirut (isold, Badaro, Beirut) <https://www.isoldrealestate.com/real-estate/property/44909-apartment-for-sale-badaro>
- Evidence: “*Very close to the National Museum, the French Embassy, ​​and close to schools”
- In the text: … 4 Parking: 2 Type: Apartment About this apartment Fully Furnished 340 m2 apartment for sale/rent in Badaro - Prime Location Entrance 4 bedrooms 4 bathrooms 1 dining room 1 living room Fitted kitchen Office area Balconies Heating, AC Generator 2 parking spots *Very close to the National Museum, the French Embassy, ​​and close to schools -Rent price 26,000k $ per year / 2200$ per month -Selling price 850.000$ -negotiable

Reading: [x] right   [ ] wrong   [ ] mention, not nearness   Note: the page offers the flat for sale and for rent

### NEAR 4470 -> sabis-adma

11 of 20. Edge 13823: listing 4470 NEAR **SABIS International School, Adma** (distance: step)

- Listing: prime location/spacious /well-maintained building/Kfaryassine,KESEROUAN/كفرياسين /REF#CA142967 (confidence, Kfaryassine, Keserwan) <https://confidencerealestate.com/property/51904>
- Evidence: “على بُعد خطوات من SABIS – Adma”
- In the text: …فرياسين | جاهزة للسكن | بالقرب من SABIS شقة جاهزة للسكن تقع في موقع مميز في كفرياسين، وتتميّز بمساحات داخلية واسعة وتصميم عملي ومريح. تتألف الشقة من 3 غرف نوم، 3 حمامات، وصالون وسفرة واسعة، بالإضافة إلى 3 شرفات موزعة على الشقة. تقع ضمن مبنى مرتب ومحافظ عليه، وعلى بُعد خطوات من SABIS – Adma، ما يجعلها خياراً مثالياً للعائلات الباحثة عن موقع مريح وقريب من المدارس والخدمات. تتألف الشقة من: • 3 غرف نوم • 3 حمامات • صالون وسفرة واسعة مع شرفة • مطبخ مع شرفة • 3 شرفات • موقف سيارة واحد تحت الأرض • مواقف للزوار • جاهزة للسكن السعر: 800$ + عمولة شهر

Reading: [x] right   [ ] wrong   [ ] mention, not nearness   Note:

### NEAR 13753 -> casino-du-liban

12 of 20. Edge 36552: listing 13753 NEAR **Casino du Liban** (distance: a minute's drive)

- Listing: 350 sqm Apartment for rent in Ghazir/غزير (confidence, Ghazir, Keserwan) <https://confidencerealestate.com/property/3933>
- Evidence: “على بعد دقيقة واحدة فقط بالسيارة من كازينو لبنان”
- In the text: 350 sqm Apartment for rent in Ghazir/غزير Description شقة فسيحة الحجم وشبه مفروشة بذوق رفيع، تقع في حي غزير المرغوب فيه، على بعد دقيقة واحدة فقط بالسيارة من كازينو لبنان و30 ثانية من الطريق السريع. إنه يوفر مساحة معيشة مثالية لعائلة كبيرة. وحدة الإيجار الرائعة هذه متاحة بسعر خاص، وتوفر الرفاهية والسهولة للمستأجرين المميزين. تتميز هذه الشقة بغرفة وفيرة ومرافق عصرية، وتضمن أسلوب حياة راقيًا ومريحًا. اغتنم هذه الفرصة الاستثنائية…
- Also: “merely a minute's drive from Casino du Liban”

Reading: [x] right   [ ] wrong   [ ] mention, not nearness   Note:

### NEAR 1004 -> lau-beirut

13 of 20. Edge 36571: listing 1004 NEAR **LAU Beirut campus** (distance: Very close)

- Listing: Apartment for sale in Hamra, Beirut (isold, Hamra, Beirut) <https://www.isoldrealestate.com/real-estate/property/41721-apartment-for-sale-hamra>
- Evidence: “Proximity: Very close to LAU”
- In the text: …Balconies: 1 shared by 2 bedrooms, 1 in the kitchen, 1 with 2 spacious living rooms - Kitchen: Includes 1 balcony + 1 extra room + bathroom - Additional Rooms: 1 guest room - Parking: 1 spot (if rented), 2 spots (if purchased, floors 8-13) *Prime Location:* - Proximity: Very close to LAU - Convenience: A few minutes from the sea *For Sale:* - 3rd Floor: $625,000 - 5th Floor: $655,000 - 7th Floor: $685,000 - 8th Floor: $700,000 - 9th Floor: $715,000 - 11th Floor: $745,000 - 13th Floor: $775,000 Rental Price:floor 7/9 1700$ 3 months in advance

Reading: [x] right   [ ] wrong   [ ] mention, not nearness   Note:

### NEAR 4833 -> russian-embassy

14 of 20. Edge 36899: listing 4833 NEAR **Embassy of Russia** (distance: next to)

- Listing: Warehouse/Long-term lease/ 12-meter height/Corniche El Mazraa,beirut/كورنيش المزرعة/REF#AU140971 (confidence, Beirut, Beirut) <https://confidencerealestate.com/property/49534>
- Evidence: “Location: Corniche El Mazraa, next to Russian Embassy - Strategic & accessible location”
- In the text: Warehouse/Long-term lease/ 12-meter height/Corniche El Mazraa,beirut/كورنيش المزرعة/REF#AU140971 Description مستودع مميز للإيجار - كورنيش المزرعة - بجانب السفارة الروسية | 1000 متر مربع* فرصة ممتازة للشركات والمعامل والمطابع - للإيجار الطويل الأمد! *المواصفات:* - *المساحة*: 1000 متر مربع - *الموقع*: كورنيش المزرعة - جانب السفارة الروسية - موقع استراتيجي وسهل الوصول - *الارتفاع*: جزء منه بارتفاع 12 متر - مثالي للتخزين العالي - *التقسيم*: يحتوي على مكتب خاص + 5 حمامات + غرفة خاصة للموظفين - *المدخل*: نزلة كميون كبير 

Reading: [x] right   [ ] wrong   [ ] mention, not nearness   Note:

### NEAR 4353 -> aub

15 of 20. Edge 36487: listing 4353 NEAR **American University of Beirut (AUB)** (distance: minutes)

- Listing: fully furnished dorm / fully equipped/easy access to AUB/Bliss,beirut/بليس /REF#TD143539 (confidence, Hamra, Beirut) <https://confidencerealestate.com/property/52549>
- Evidence: “easy access to AUB/Bliss,beirut/بليس”
- In the text: fully furnished dorm / fully equipped/easy access to AUB/Bliss,beirut/بليس /REF#TD143539 Description ‎تتألف هذه الشقة من: ‎غرفة نوم 1 1 حمام ‎1 غرف معيشة 1 ‎مطبخ مصعد شقة مفروشة يوجد عدة خيارات شامل كل الخدمات ‎السعر: 900 دولار بالشهر + شهر عمولة ? لمزيد من المعلومات لا تتردد في الاتصال بنا على: [removed] TD143539 AQ
- Also: “easy access to AUB/Bliss,beirut/بليس”
- Also: “just minutes away from AUB and AUB Medical Center”

Reading: [x] right   [ ] wrong   [ ] mention, not nearness   Note: the title only says easy access; the description says minutes away

### NEAR 4310 -> lau-beirut

16 of 20. Edge 25462: listing 4310 NEAR **LAU Beirut campus** (distance: walking distance)

- Listing: RENTAL DEAL/Fully Furnished/ well-maintained building/Hamra,BEIRUT/Labban Street/الحمراء / REF#HL139609 ! (confidence, Hamra, Beirut) <https://confidencerealestate.com/property/47714>
- Evidence: “على مسافة قريبة سيرًا على الأقدام من LAU”
- In the text: … ومطبخ واسع، بالإضافة إلى نظام UPS، موقف سيارة، ومصعد يعمل على مدار الساعة. تتألف الشقة من: غرفتي نوم عادية غرفة نوم ماستر 3 حمامات صالون غرفة طعام مطبخ واسع موقف سيارة المميزات: مفروشة بالكامل نظام UPS مركّب موقف سيارة متوفر مصعد 24/7 موقع مميز في شارع لبّان على مسافة قريبة سيرًا على الأقدام من LAU طابق متوسط السعر: $1,500 شهريًا + عمولة شهر واحد للمزيد من المعلومات، يرجى التواصل معنا: [removed] HL139609 R
- Also: “Walking distance from LAU”

Reading: [x] right   [ ] wrong   [ ] mention, not nearness   Note:

### NEAR 610 -> rizk-hospital

17 of 20. Edge 36633: listing 610 NEAR **LAU Medical Center - Rizk Hospital** (distance: walking distance)

- Listing: Furnished apartment for rent in Achrafieh, Beirut (isold, Achrafieh, Beirut) <https://www.isoldrealestate.com/real-estate/property/52918-apartment-for-rent-achrafieh>
- Evidence: “Walking Distance to Rizk Hospital & LAU Medical Center”
- In the text: …ious Bedrooms 🚿 2 Modern Bathrooms 🍽️ Open-Concept Kitchen with Appliances ❄️ Air Conditioning in the Apartment 🛋️ Cozy Living Room 📺 Smart TV & Comfortable Seating Area 🧺 Washing Machine Included 🌙 Quiet & Safe Neighborhood – Ideal for Studying and Resting 📍 Walking Distance to Rizk Hospital & LAU Medical Center 💙 Whether you’re working long hospital shifts or studying for exams, this apartment offers the comfort and tranquility you need after a busy day. Monthly rent: 1350 $

Reading: [x] right   [ ] wrong   [ ] mention, not nearness   Note:

### NEAR 4304 -> lau-beirut

18 of 20. Edge 25085: listing 4304 NEAR **LAU Beirut campus** (distance: 1 min)

- Listing: Apartment for Rent/Fully furnished/ Renovated/Main road /HAMRA-BEIRUT/حمرا/REF#HB141450 (confidence, Hamra, Beirut) <https://confidencerealestate.com/property/50105>
- Evidence: “It’s located 1 min away from LAU”
- In the text: Apartment for Rent/Fully furnished/ Renovated/Main road /HAMRA-BEIRUT/حمرا/REF#HB141450 Description Beirut/Hamra apartment for Rent . Main road A 225 SQM apartment for rent in Hamra. It’s located 1 min away from LAU and surrounded by all Hamra’s amenities. It’s a fully renovated and furnished apartment in a well maintained building. All appliances and kitchen appliances from A-Z are available and nonused. Apartment layout 1 master bedroom 2 regular bedrooms 2 Living area…

Reading: [x] right   [ ] wrong   [ ] mention, not nearness   Note:

### NEAR 670 -> mount-lebanon-hospital

19 of 20. Edge 36473: listing 670 NEAR **Mount Lebanon Hospital** (distance: walking distance)

- Listing: Apartment with a terrace for rent in Hazmieh, Baabda (isold, Hazmieh, Baabda) <https://www.isoldrealestate.com/real-estate/property/33637-apartment-for-rent-hazmieh>
- Evidence: “walking distance to City Center and Mount Lebanon Hospital”
- In the text: Apartment with a terrace for rent in Hazmieh, Baabda Key facts: Size: 258 m² Bedrooms: 3 Bathrooms: 5 Floor: 8 Type: Apartment About this apartment A furnished 258 m2 duplex apartment with a terrace and a view for rent in Hazmieh Strategic location ! walking distance to City Center and Mount Lebanon Hospital, 10 min to the airport and 5 min to Achrafieh, Baabda and Hotel Dieu. Level: 8 3 bedrooms (1 master) 5 bathrooms 1 living room 1 sitting room A terrace is available Built in Kitchen appliances Price: 1,500$ / month + commission (Cash Payment)

Reading: [x] right   [ ] wrong   [ ] mention, not nearness   Note:

### NEAR 13515 -> us-embassy

20 of 20. Edge 36842: listing 13515 NEAR **Embassy of the United States, Awkar** (distance: 2 minutes)

- Listing: Terrace, 2 covered parking, Dik El Mehdi/ديك المحدي REF#KD132800 (confidence, Dik El Mehdi, Metn) <https://confidencerealestate.com/property/39241>
- Evidence: “2 minutes away from the American Embassy in Awkar.”
- In the text: Terrace, 2 covered parking, Dik El Mehdi/ديك المحدي REF#KD132800 Description For rent Luxurious Apartment located in Deek El Mehdi in Metn area 2 minutes away from the American Embassy in Awkar. This exceptional apartment offers generous living spaces and a huge private terrace, perfect for relaxing or entertaining. Situated in a calm and peaceful neighborhood, yet conveniently close to the road, you get the best of both worlds. The property features…

Reading: [x] right   [ ] wrong   [ ] mention, not nearness   Note:

## HAS_AMENITY

### HAS_AMENITY 2262 -> 24/7 electricity

1 of 20. Edge 36734: listing 2262 HAS_AMENITY **24/7 electricity**

- Listing: Office for rent in Sin El Fil, Metn (isold, Sin El Fil, Metn) <https://www.isoldrealestate.com/real-estate/property/47944-office-for-rent-sin-el-fil>
- Evidence: “Primary and emergency power generators (24/7 electricity)”
- In the text: …, such as: • Split A/C units • Double-glazed façades • 24/7 security • Professional facility management • Nearby cafés and lounges for informal meetings and breaks The building offers additional top-tier amenities: • Shared meeting rooms on the ground floor • Primary and emergency power generators (24/7 electricity) • Visitor and tenant underground parking • Fire alarm system • Water well • 6 high-speed elevators • And much more

Reading: [x] right   [ ] wrong   [ ] mention, not nearness   Note:

### HAS_AMENITY 10364 -> parking

2 of 20. Edge 36890: listing 10364 HAS_AMENITY **parking**

- Listing: Furnished apartment for rent in Blat, Jbeil (isold, Blat, Jbeil) <https://www.isoldrealestate.com/real-estate/property/53689-apartment-for-rent-blat>
- Evidence: “- Parking”
- In the text: Furnished apartment for rent in Blat, Jbeil Features - Mountain view - Balcony - Furnished - Parking - Double glazing Location

Reading: [x] right   [ ] wrong   [ ] mention, not nearness   Note:

### HAS_AMENITY 13261 -> parking

3 of 20. Edge 36794: listing 13261 HAS_AMENITY **parking**

- Listing: prime area,holiday beach,Zouk Mosbeh, Keserouan/زوق مصبح REF#CI137297 (confidence, Zouk Mosbeh, Keserwan) <https://confidencerealestate.com/property/44002>
- Evidence: “Covered Parking”
- In the text: …on: 1 area icon: 60 prime area,holiday beach,Zouk Mosbeh, Keserouan/زوق مصبح REF#CI137297 Details: Type: Chalet & cabin Listed: 09/06/2026 Condition: Ready Payment Type: Cash Ownership: Private Furnished: Fully Furnished Reference: #CI137297 Amenities Balcony Covered Parking Description Furnished Chalet For Rent In holiday beach zouk mosbeh : - 60 Sqm - 1 Bedroom - 1 Bathroom - Open Kitchen - Balcony - 1 underground parking - pool access Price: 13,000$ Yearly + 1-month Commission. FOR FURTHER INFO, DO NOT HESITATE TO CONTACT US A…

Reading: [x] right   [ ] wrong   [ ] mention, not nearness   Note:

### HAS_AMENITY 699 -> balcony

4 of 20. Edge 36461: listing 699 HAS_AMENITY **balcony**

- Listing: Sea-view apartment for rent in Dbaye, Metn (isold, Dbayeh, Metn) <https://www.isoldrealestate.com/real-estate/property/25668-apartment-for-rent-dbaye>
- Evidence: “Balcony”
- In the text: Sea-view apartment for rent in Dbaye, Metn Features - Sea view - Balcony - Furnished - Parking - Maid's room - Heating - Concierge - Security - Luxury finishing Location

Reading: [x] right   [ ] wrong   [ ] mention, not nearness   Note:

### HAS_AMENITY 1520 -> air conditioning

5 of 20. Edge 36525: listing 1520 HAS_AMENITY **air conditioning**

- Listing: Office for rent in Beirut , Saifi (pbm, Saifi, Beirut) <https://pbm-leb.com/en/property/5692174>
- Evidence: “24/7 security, CCTV surveillance, controlled access, high-speed fiber connectivity, air conditioning, elevator access, and backup power systems”
- In the text: …ce according to different business requirements. Its convenient accessibility makes it suitable for consulting firms, administrative offices, and various professional activities. The property benefits from a professionally managed commercial building offering 24/7 security, CCTV surveillance, controlled access, high-speed fiber connectivity, air conditioning, elevator access, and backup power systems. Strategically positioned near Downtown Beirut and Gemmayzeh, the office provides convenient access to major business districts, banks, restaurants, and essential services. The office is available for $25,375 per year. An excellent opportunity for businesses …

Reading: [x] right   [ ] wrong   [ ] mention, not nearness   Note:

### HAS_AMENITY 4282 -> swimming pool

6 of 20. Edge 36384: listing 4282 HAS_AMENITY **swimming pool**

- Listing: core and shell,Prime area,Tower 44, Dekwaneh, Metn/دكوانه REF#LT136259 (confidence, Dekwaneh, Metn) <https://confidencerealestate.com/property/42929>
- Evidence: “Swimming pool”
- In the text: …ooms and area: area icon: 60 core and shell,Prime area,Tower 44, Dekwaneh, Metn/دكوانه REF#LT136259 Details: Type: Commercial Listed: 14/05/2026 Condition: Under Construction Payment Type: Cash Ownership: Private Reference: #LT136259 Amenities Covered Parking Swimming pool Gym Description

Reading: [x] right   [ ] wrong   [ ] mention, not nearness   Note: from the site's amenity list of a building under construction

### HAS_AMENITY 4998 -> concierge

7 of 20. Edge 36782: listing 4998 HAS_AMENITY **concierge**

- Listing: RENTAL OFFICE/Sodeco,BEIRUT/السوديكو/Prime Location on a Main Commercial Street/ REF#MM140057 ! (confidence, Sodeco, Beirut) <https://confidencerealestate.com/property/48447>
- Evidence: “Concierge Service & Security”
- In the text: RENTAL OFFICE/Sodeco,BEIRUT/السوديكو/Prime Location on a Main Commercial Street/ REF#MM140057 ! Description -Excellent Environment for Medical and Professional Activities -2 Elevators -Concierge Service & Security -Easy Access for Patients and Clients -Public Parking Nearby -Close to Hospitals, Banks & Major Roads -Bright Spaces -Flexible Layout -Excellent Investment Opportunity For more information: [removed] MM140057 فرصة مميزة لتملك مكتب في السوديكو مباشرة على شارع …

Reading: [x] right   [ ] wrong   [ ] mention, not nearness   Note:

### HAS_AMENITY 4578 -> balcony

8 of 20. Edge 36594: listing 4578 HAS_AMENITY **balcony**

- Listing: FOR RENT/SPACIOUS SEA-VIEW/PRIME LOCATION IN FATQA,KESEROUAN/فتقا/REF#CA142444 ! (confidence, Fatqa, Keserwan) <https://confidencerealestate.com/property/51300>
- Evidence: “2 wide balconies”
- In the text: …me location in Fatqa, offering spacious interiors, privacy, and an open view. The apartment features 3 Master bedrooms, 5 bathrooms, a huge living and dining area, and a huge kitchen with a maid’s room. The property benefits from 2 underground parking spaces, 2 wide balconies, and concierge service. Located in a well-maintained building with only 1 apartment per floor, this apartment offers an excellent combination of privacy, comfort, and a premium location. This apartment consists of: 3 Master Bedrooms 5 Bathrooms Huge Living & …

Reading: [x] right   [ ] wrong   [ ] mention, not nearness   Note:

### HAS_AMENITY 505 -> swimming pool

9 of 20. Edge 36611: listing 505 HAS_AMENITY **swimming pool**

- Listing: Sea-view chalet for rent in Halat, Jbeil (isold, Halat, Jbeil) <https://www.isoldrealestate.com/real-estate/property/53576-chalet-for-rent-halat>
- Evidence: “*Swimming Pool”
- In the text: …ut this chalet *Fully Furnished Chalet For Rent In Halat with open Sea View* -City: Halat -Surface area : 50 sqm -Price: 500$/month (Yearly) - Bedrooms: 1 - Bathrooms: 1 - Living rooms: 1 - Balcony: 1 - Parking spots: 1 Underground - Features : *Open Sea View *Swimming Pool *Fully Furnished *Fully Decorated *High-end Finishing *Close To All Amenities *Prime Location *Calm Area *Double Wall *Double Glass *AC *Gypsum *Lighting

Reading: [x] right   [ ] wrong   [ ] mention, not nearness   Note:

### HAS_AMENITY 13722 -> security

10 of 20. Edge 36651: listing 13722 HAS_AMENITY **security**

- Listing: #RE108290.170sqm Luxurious Apartment in Achrafie (confidence, Achrafieh, Beirut) <https://confidencerealestate.com/property/8265>
- Evidence: “24/7 Security”
- In the text: …rut's finest locations. This 170sqm Apartment consists of: -Salon -Dining Room -Equipped Kitchen -1 Master Bedroom -2 Regular Bedrooms -4 Bathrooms -Maid's Room Extra Features: -Pool and Gym Access -City View -Underground Parking -Central Heating and Cooling -24/7 Security -Concierge Services -3 Elevators (1 for Services) Price: 2000$/Month + 1 month commission. FOR FURTHER INFORMATION DO NOT HESITATE TO CONTACT US ON [removed] RE108290 اكتشف هذه الشقة الفاخرة للإيجار بمساحة 170 مترًا مربعًا والتي تقع في برج الأشرفية المرموق. ا…

Reading: [x] right   [ ] wrong   [ ] mention, not nearness   Note:

### HAS_AMENITY 1077 -> concierge

11 of 20. Edge 36474: listing 1077 HAS_AMENITY **concierge**

- Listing: Furnished apartment for rent in Ain El Remmaneh, Baabda (isold, Ain El Remmaneh, Baabda) <https://www.isoldrealestate.com/real-estate/property/49743-apartment-for-rent-ain-el-remmaneh>
- Evidence: “Concierge”
- In the text: …ded) 2 Bedrooms 2 bathrooms 2 big balconies Small dressing room 1 covered parking spot (parking lot next to building also available ) Features: Calm area Open city view Prime location(3min from main road) Fully furnished Fully decorated Fine Furniture Chimney Concierge 24-7 elevator + electricity Rental price : 1100$ (6 months in advance)

Reading: [x] right   [ ] wrong   [ ] mention, not nearness   Note:

### HAS_AMENITY 4285 -> parking

12 of 20. Edge 36644: listing 4285 HAS_AMENITY **parking**

- Listing: Breathtaking Sea View ,Ready to move, Chalet Halat /حالات REF#YH135223 (confidence, Halat, Jbeil) <https://confidencerealestate.com/property/41824>
- Evidence: “موقف سيارات تحت الأرض”
- In the text: …قامة طويلة الأمد، هنا تلتقي الراحة بأسلوب حياة يُشعرك وكأنك في بيتك. يتكون هذا الشاليه من: - غرفة معيشة - غرفة نوم - مطبخ صغير - حمام - شرفة ميزات إضافية: - كهرباء متوفرة على مدار الساعة - أمن على مدار الساعة - خدمة الاستقبال والإرشاد - مسابح للكبار والصغار - موقف سيارات تحت الأرض - منتجع عائلي - إطلالة خلابة على البحر - شرفة واسعة - إطلالة مباشرة على المسبح - مجهز بالكامل وجاهز للسكن رسوم الإيجار: 3000 دولار أمريكي إيجار موسمي (6 أشهر) + عمولة شهر واحد للمزيد من المعلومات، يرجى الاتصال بنا على الرقم [removed] YH135223 LU
- Also: “underground parking”

Reading: [x] right   [ ] wrong   [ ] mention, not nearness   Note:

### HAS_AMENITY 13332 -> security

13 of 20. Edge 36711: listing 13332 HAS_AMENITY **security**

- Listing: Commercial Building ,Ready to move in ,Zalka, Metn/زلقا REF#BS136217 (confidence, Zalka, Metn) <https://confidencerealestate.com/property/42886>
- Evidence: “Gated Commercial Building with concierge and security 24 hours many lots of parkings available upon request with private generator additional to Fiber optic”
- In the text: Commercial Building ,Ready to move in ,Zalka, Metn/زلقا REF#BS136217 Description Office for Rent 220 sqm located seconds from Highway in a Very Known Building. Gated Commercial Building with concierge and security 24 hours many lots of parkings available upon request with private generator additional to Fiber optic. The office is located in the ground floor near the Lobby 220 m2 divided into many Rooms with gypsum board partitioning. Kitchinette with Wc's Ac installation existing 3 parking spots related to the office Visitors parking Many available parking spots for wor…

Reading: [x] right   [ ] wrong   [ ] mention, not nearness   Note:

### HAS_AMENITY 2246 -> gym

14 of 20. Edge 18404: listing 2246 HAS_AMENITY **gym**

- Listing: Chalet for rent in Tabarja, Keserwan (isold, Tabarja, Keserwan) <https://www.isoldrealestate.com/real-estate/property/47613-chalet-for-rent-tabarja>
- Evidence: “*Access to all amenities: Pools ,Beach, Gym, Basketball, Tennis, Football, ping pong ,bicycles etc..”
- In the text: Chalet for rent in Tabarja, Keserwan Key facts: Size: 15 m² Bedrooms: 1 Bathrooms: 1 Floor: 7 Type: Chalet About this chalet A 15 m2 Chalet for rent in Tabarja Level: 7 2 sofas that turn into bed 1 bathroom Kitchenette *Access to all amenities: Pools ,Beach, Gym, Basketball, Tennis, Football, ping pong ,bicycles etc.. RentaL:2700$ (Summer Season) (May till end of September) * 550$ deposit -They will give them back to them once they finish the season..just to make sure that they didn't break anything in the compound

Reading: [x] right   [ ] wrong   [ ] mention, not nearness   Note: the gym of the resort, open to the chalet

### HAS_AMENITY 13577 -> water well

15 of 20. Edge 36832: listing 13577 HAS_AMENITY **water well**

- Listing: balcony, Storage room, split Ac, jnah, mariott/الجناح REF#HU131416 (confidence, Jnah, Beirut) <https://confidencerealestate.com/property/37737>
- Evidence: “Sweet water well”
- In the text: …room ‎* Kitchen fully equipped ‎* 4 bedrooms ( 2 master) ‎* 5 bathrooms ‎ ‎More features: ‎ * big balcony ‎* laundry room ‎* Maid's room ‎* Storage room ‎* split Ac in all rooms ‎* Central Heating and cooling system ‎* 3 parkings spots ‎* Electricity 24/24 ‎* Sweet water well ‎ ‎‎ ‎FOR FURTHER INFORMATION, DO NOT HESITATE TO CONTACT US AT : ‎ ‎[removed] ‎ ‎ HU131416 للإيجار | شقة فاخرة400 م² – الجناح (منطقة ماريوت) شقة واسعة بمساحة 400 متر مربع تقع في مبنى جديد وفخم في منطقة ماريوت – الجناح. تتمركز في طابق مرتفع وتتمتع بـ هدوء تام…

Reading: [x] right   [ ] wrong   [ ] mention, not nearness   Note:

### HAS_AMENITY 13188 -> security

16 of 20. Edge 12937: listing 13188 HAS_AMENITY **security**

- Listing: LUXURY RESIDENCE, PRIME LOCATION, ACHRAFIEH-BEIRUT, اشرفية , REF#AM138638 (confidence, Achrafieh, Beirut) <https://confidencerealestate.com/property/45624>
- Evidence: “Security 24/7”
- In the text: …. This 450sqm property consists of: 1st floor -2 master bedrooms -2 regular bedrooms -Spacious Salon -Living room -Dining room -Kitchen -Helper’s room with WC -2 Terraces Added values: -3 parking spots -Driver’s rest room -Cave -Two elevators -Height ceiling -Security 24/7 -Double gated entrance -Overlooking one of beirut’s most valuable mansions. -Building designed by one of the greatest Italian Architect. For more information please contact us on [removed] AM138638 شقة فاخرة للإيجار بمساحة 450 م² في الأشرفية – شارع لبنان

Reading: [x] right   [ ] wrong   [ ] mention, not nearness   Note:

### HAS_AMENITY 13722 -> heating

17 of 20. Edge 36650: listing 13722 HAS_AMENITY **heating**

- Listing: #RE108290.170sqm Luxurious Apartment in Achrafie (confidence, Achrafieh, Beirut) <https://confidencerealestate.com/property/8265>
- Evidence: “Central Heating and Cooling”
- In the text: …ving experience in one of Beirut's finest locations. This 170sqm Apartment consists of: -Salon -Dining Room -Equipped Kitchen -1 Master Bedroom -2 Regular Bedrooms -4 Bathrooms -Maid's Room Extra Features: -Pool and Gym Access -City View -Underground Parking -Central Heating and Cooling -24/7 Security -Concierge Services -3 Elevators (1 for Services) Price: 2000$/Month + 1 month commission. FOR FURTHER INFORMATION DO NOT HESITATE TO CONTACT US ON [removed] RE108290 اكتشف هذه الشقة الفاخرة للإيجار بمساحة 170 مترًا مربعًا والتي تقع في برج الأش…

Reading: [x] right   [ ] wrong   [ ] mention, not nearness   Note:

### HAS_AMENITY 929 -> parking

18 of 20. Edge 36710: listing 929 HAS_AMENITY **parking**

- Listing: Chalet with a mountain view for rent in Faitroun, Keserwan (isold, Faitroun, Keserwan) <https://www.isoldrealestate.com/real-estate/property/49999-chalet-for-rent-faitroun>
- Evidence: “Parking”
- In the text: Chalet with a mountain view for rent in Faitroun, Keserwan Features - Mountain view - Balcony - Parking Location

Reading: [x] right   [ ] wrong   [ ] mention, not nearness   Note:

### HAS_AMENITY 13237 -> storage room

19 of 20. Edge 25072: listing 13237 HAS_AMENITY **storage room**

- Listing: very quiet area, prime location, metn, cornet chahwan/قرنة شهوان REF#OU137851 (confidence, Cornet Chahwan, Metn) <https://confidencerealestate.com/property/44596>
- Evidence: “Storage room”
- In the text: …ve bathrooms, a large fully equipped kitchen featuring a fireplace and heating system, and a second section of a large living room with an entertainment area and a 2 terraces with a magnificent view. It also includes two parking spaces, visitor parking, and a storage room. All in a new and distinctive building. This duplex comprises 2 salons A huge sitting room Dining room Kitchen 4 bedrooms 5 bathrooms Maid's room with private bathroom Additional features Calm area Easy access. Panoramic view chimney Heating system Fully furn…

Reading: [x] right   [ ] wrong   [ ] mention, not nearness   Note:

### HAS_AMENITY 2258 -> heating

20 of 20. Edge 25497: listing 2258 HAS_AMENITY **heating**

- Listing: Sea-view apartment for rent in Sahel Alma, Keserwan (isold, Sahel Alma, Keserwan) <https://www.isoldrealestate.com/real-estate/property/47840-apartment-for-rent-sahel-alma>
- Evidence: “*Heating systems (Installation)”
- In the text: …end Finishing *Close To All Amenities *Age : 3 *Prime Location *Calm Area *Double Wall *Double Glass *Modern architecture building *Luxury entrance *Private Entrance *Visitors parking *Electric Gate *Central AC to cover main areas *AC independent for bedrooms *Heating systems (Installation) *Gypsum *Lighting *Videophone *Brand New *Decorated *Storage room *Electric shutters Price: 1000$/ month

Reading: [ ] right   [x] wrong   [ ] mention, not nearness   Note: the text says the installation for heating, not heating itself; read strictly

## IN_PROJECT

### IN_PROJECT 13614 -> forty-four-tower

1 of 2. Edge 36482: listing 13614 IN_PROJECT **Forty Four Tower**

- Listing: Office in the prestigious Forty Four Tower, dekwaneh REF#EE129644 (confidence, Dekwaneh, Metn) <https://confidencerealestate.com/property/35764>
- Evidence: “Office in the prestigious Forty Four Tower, dekwaneh REF#EE129644”
- In the text: Office in the prestigious Forty Four Tower, dekwaneh REF#EE129644 Rooms and area: area icon: 65 Office in the prestigious Forty Four Tower, dekwaneh REF#EE129644 Details: Type: Commercial Listed: 04/12/2025 Condition: Ready Payment Type: Cash Ownership: Private Reference: #EE129644 Amenities Description

Reading: [x] right   [ ] wrong   [ ] mention, not nearness   Note:

### IN_PROJECT 13263 -> zaarour-club

2 of 2. Edge 36553: listing 13263 IN_PROJECT **Zaarour Club**

- Listing: Mountain view, Prime location, zaarour club/نادي زعرور REF#JJ137400 (confidence, Zaarour, Metn) <https://confidencerealestate.com/property/44115>
- Evidence: “New chalet for rent in Zaarour Club”
- In the text: Mountain view, Prime location, zaarour club/نادي زعرور REF#JJ137400 Description Price 1100$ + 1 Month commission New chalet for rent in Zaarour Club, offering a total area of 88 sqm in a prime mountain location. This modern property features one comfortable bedroom, two bathrooms, bright living spaces, a cozy fireplace, and a beautiful view of the surrounding mountains. Residents can also enjoy access to …

Reading: [x] right   [ ] wrong   [ ] mention, not nearness   Note:
