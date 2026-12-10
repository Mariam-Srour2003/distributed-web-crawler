# Second check of the seed: names the model gave that the seed lacks

Written by `crawler graph lacking`. The model named these as landmarks
or projects in the listings; the seed (`graph/landmarks.yaml`) does not
know them, so each was refused and no edge was made. They are ranked by
the number of listings that name them. **Nothing from this list enters
the seed before it is marked here.**

For each name put an `x` in one box. **add to the seed**: it is one
real landmark or project, worth an edge; write after "Note:" what it
is and where it stands if the examples do not say. **leave out**: it is
not one thing (a kind of place, a street, a wrong reading).

Left out of the list by a rule, with no judgement: a name of which
nothing is left after taking away every place the graph knows and the
general words (highway, road, restaurants, schools, amenities, ...; the
full list is `GENERAL` in `src/crawler/graph/lacking.py`). Those names
are at the end of this file with their counts.

527 names from 724 listings are refused for this reason in all:
139 are listed below, 189 are plain place names,
186 are general words and 13 are in the seed already
under the other type.

Marks so far: 0 to add, 0 to leave out, 139 not marked.
Writing this file again keeps the marks and the notes.

### port of beirut

1. **Port of Beirut**: 4 listings. The model gave it as: Landmark 6.

- “Commercial Space for Rent – Highway near Port of Beirut REF#EE125200” (confidence, Beirut Port, Beirut) <https://confidencerealestate.com/property/30821>
- “directly facing Port of Beirut” (confidence, Mar Mkhayel, Beirut) <https://confidencerealestate.com/property/51941>
- “situated in a prime and strategic area close to the Port of Beirut and all essential commercial facilities” (confidence, Borj Hammoud, Metn) <https://confidencerealestate.com/property/41867>

Check: [x] add to the seed   [ ] leave out   Note: New landmark (port), Beirut. Other names: Beirut Port, مرفأ بيروت. "Beirut Port" is also a locality of the places table: a listing in it is in the place, not near it.

### foch street

2. **Foch Street**: 3 listings. The model gave it as: Landmark 3.

- “موقع مميز جداً في قلب بيروت التجاري” (confidence, Other in Beirut, Beirut) <https://confidencerealestate.com/property/48015>
- “Located in a prime location in Downtown Beirut near foch street and beirut souks” (confidence, Downtown, Beirut) <https://confidencerealestate.com/property/26005>
- “Position your brand in Beirut’s most prestigious commercial hub. This versatile 135 SQM space on the iconic Foch Street is designed for entrepreneurs who settle for nothing but the best.” (confidence, Downtown, Beirut) <https://confidencerealestate.com/property/38912>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### port

3. **Port**: 3 listings. The model gave it as: Landmark 5.

- “Minutes from Port” (confidence, Dora, Metn) <https://confidencerealestate.com/property/49069>
- “Minutes from Port” (confidence, Dora, Metn) <https://confidencerealestate.com/property/49066>
- “close to the port and all main facilities” (confidence, Borj Hammoud, Metn) <https://confidencerealestate.com/property/40383>

Check: [ ] add to the seed   [x] leave out   Note: "Port" alone is too general.

### adma

4. **Adma**: 2 listings. The model gave it as: Landmark 2.

- “Rent now this 165 sqm warehouse in adma for 800$/month!” (confidence, Adma w Dafnah, Keserwan) <https://confidencerealestate.com/property/41125>
- “located in a gated compound, and it has a wonderful view!” (confidence, Adma w Dafnah, Keserwan) <https://confidencerealestate.com/property/50843>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### armenia street

5. **Armenia street**: 2 listings. The model gave it as: Landmark 2.

- “5 min walking to Armenia street.” (isold, Geitawi, Beirut) <https://www.isoldrealestate.com/real-estate/property/47703-apartment-for-rent-geitawi>
- “Commercial shop for rent in Bourj Hammoud, next to Armenia Street” (confidence, Borj Hammoud, Metn) <https://confidencerealestate.com/property/49283>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### faqra club

6. **faqra club**: 2 listings. The model gave it as: Landmark 2.

- “1 min away from faqra club” (isold, Faqra, Keserwan) <https://www.isoldrealestate.com/real-estate/property/53225-chalet-for-rent-faqra>
- “*1 min away from faqra club” (isold, Faqra, Keserwan) <https://www.isoldrealestate.com/real-estate/property/53670-chalet-for-rent-faqra>

Check: [x] add to the seed   [ ] leave out   Note: New landmark: Faqra Club, in Faqra (Kfardebian), Keserwan. Other name: Fakra Club.

### holiday beach

7. **Holiday Beach**: 2 listings. The model gave it as: Landmark 2.

- “في منتجع هوليداي بيتش زوق مصبح” (confidence, Zouk Mosbeh, Keserwan) <https://confidencerealestate.com/property/51172>
- “Furnished Chalet For Rent In holiday beach zouk mosbeh” (confidence, Zouk Mosbeh, Keserwan) <https://confidencerealestate.com/property/44002>

Check: [x] add to the seed   [ ] leave out   Note: New project: Holiday Beach resort, Zouk Mosbeh, Keserwan. Other name: هوليداي بيتش.

### new jdeideh square

8. **NEW JDEIDEH SQUARE**: 2 listings. The model gave it as: Landmark 3.

- “Directly on NEW JDEIDEH SQUARE and Facing Municipality” (confidence, Jdeideh, Metn) <https://confidencerealestate.com/property/41398>
- “Directly in NEW JDEIDEH Square” (confidence, Jdeideh, Metn) <https://confidencerealestate.com/property/41397>

Check: [x] add to the seed   [ ] leave out   Note: New landmark (square): New Jdeideh Square, Jdeideh, Metn.

### خدمات والمرافق

9. **الخدمات والمرافق**: 2 listings. The model gave it as: Landmark 2.

- “سهولة الوصول إلى مختلف الخدمات والمرافق القريبة” (confidence, Bikfaya, Metn) <https://confidencerealestate.com/property/44568>
- “قربها من مختلف الخدمات والمرافق” (confidence, Achrafieh, Beirut) <https://confidencerealestate.com/property/48057>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### واجهه البحريه

10. **الواجهة البحرية**: 2 listings. The model gave it as: Landmark 2.

- “يبعد خطوات قليلة عن بيروت سوكس، وأفضل مطاعم الجميزة، والواجهة البحرية في زيتونة باي” (confidence, Saifi, Beirut) <https://confidencerealestate.com/property/40385>
- “يبعد فقط *5 دقائق عن الواجهة البحرية*، ويتميز بسهولة الوصول لكافة الاحتياجات.” (confidence, Hamra, Beirut) <https://confidencerealestate.com/property/35028>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### وتوستراد

11. **الوتوستراد**: 2 listings. The model gave it as: Landmark 2.

- “تقع الشقة مباشرةً على الطريق الرئيسي، وعلى بُعد دقيقتين فقط من الأوتوستراد” (confidence, Hboub, Jbeil) <https://confidencerealestate.com/property/50723>
- “يقع على بُعد دقيقة واحدة فقط من الأوتوستراد” (confidence, Antelias, Metn) <https://confidencerealestate.com/property/50125>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### 44 tower

12. **44 Tower**: 1 listings. The model gave it as: Project 1.

- “Office for rent in 44 Tower – Dekwaneh” (confidence, Dekwaneh, Metn) <https://confidencerealestate.com/property/39296>

Check: [x] add to the seed   [ ] leave out   Note: Not new: another name of forty-four-tower.

### abd el wahab

13. **Abd El Wahab**: 1 listings. The model gave it as: Landmark 1.

- “easy access to major roads, essential amenities, and surrounding destinations” (confidence, Achrafieh, Beirut) <https://confidencerealestate.com/property/51647>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### abdel nasser mosque

14. **Abdel Nasser Mosque**: 1 listings. The model gave it as: Landmark 1.

- “near Abdel Nasser Mosque” (confidence, Metn, Mount Lebanon) <https://confidencerealestate.com/property/51845>

Check: [ ] add to the seed   [x] leave out   Note: One listing with no locality; cannot be placed.

### achrafieh sioufy

15. **Achrafieh - Sioufy**: 1 listings. The model gave it as: Project 1.

- “Enjoy comfortable living in the heart of Achrafieh - Sioufy with this spacious 160sqm apartment for rent.” (confidence, Sioufi, Beirut) <https://confidencerealestate.com/property/49830>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### achrafieh syoufi

16. **achrafieh-Syoufi**: 1 listings. The model gave it as: Landmark 1.

- “located on the 2nd floor of a modern and very well-maintained building in achrafieh-Syoufi” (confidence, Achrafieh, Beirut) <https://confidencerealestate.com/property/44936>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### adma kesrouan

17. **ADMA-KESROUAN**: 1 listings. The model gave it as: Landmark 1.

- “نظراً لطبيعة المكان التي توفر الخصوصية بعيداً عن الواجهات العامة” (confidence, Adma w Dafnah, Keserwan) <https://confidencerealestate.com/property/51169>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### ain el mreisse

18. **Ain El Mreisse**: 1 listings. The model gave it as: Landmark 1.

- “Location: Ain El Mreisse - Quiet residential spot near all amenities” (confidence, Ain Al Mraiseh, Beirut) <https://confidencerealestate.com/property/49755>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### airport

19. **airport**: 1 listings. The model gave it as: Landmark 1.

- “and is minutes away from the airport” (pbm, Brazilia, Baabda) <https://pbm-leb.com/en/property/5138177>

Check: [x] add to the seed   [ ] leave out   Note: Another name of the airport entry below, only as "the airport".

### allenby str

20. **Allenby Str**: 1 listings. The model gave it as: Landmark 1.

- “in a prime location right next to foch str,allenby str and place d'etoile” (confidence, Downtown, Beirut) <https://confidencerealestate.com/property/43864>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### arjess

21. **Arjess**: 1 listings. The model gave it as: Landmark 1.

- “a newly constructed commercial center in arjess” (confidence, Other in Zgharta, Zgharta) <https://confidencerealestate.com/property/35808>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### armenian street

22. **Armenian Street**: 1 listings. The model gave it as: Landmark 1.

- “Shop for rent in Bourj Hammoud – Armenian Street, prime commercial location with high visibility.” (confidence, Borj Hammoud, Metn) <https://confidencerealestate.com/property/39306>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### ashkout roundabout

23. **Ashkout roundabout**: 1 listings. The model gave it as: Landmark 1.

- “very close to Ashkout roundabout” (isold, Aachqout, Keserwan) <https://www.isoldrealestate.com/real-estate/property/46945-apartment-for-rent-aachqout>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### ashrafieh

24. **Ashrafieh**: 1 listings. The model gave it as: Landmark 1.

- “approximately 5 minutes from Mar Mikhael, Gemmayzeh, Ashrafieh, and Downtown Beirut” (confidence, Mar Mkhayel, Beirut) <https://confidencerealestate.com/property/51941>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### ashrafieh nazareth

25. **Ashrafieh-Nazareth**: 1 listings. The model gave it as: Landmark 1.

- “Experience prime living in Ashrafieh-Nazareth with this fully furnished 200sqm apartment for rent.” (confidence, Achrafieh, Beirut) <https://confidencerealestate.com/property/4399>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### baladie area

26. **Baladie Area**: 1 listings. The model gave it as: Landmark 1.

- “located in the highly active Baladie area of Bourj Hammoud” (confidence, Borj Hammoud, Metn) <https://confidencerealestate.com/property/42122>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### beirut damascus hazmieh junction

27. **Beirut Damascus - Hazmieh junction**: 1 listings. The model gave it as: Landmark 1.

- “the project is a mere 400 meters away from the Beirut Damascus - Hazmieh junction” (pbm, Brazilia, Baabda) <https://pbm-leb.com/en/property/5138177>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### beirut international airport

28. **Beirut International Airport**: 1 listings. The model gave it as: Landmark 1.

- “Approximately 7 minutes from Beirut International Airport” (isold, Achrafieh, Beirut) <https://www.isoldrealestate.com/real-estate/property/53089-clinic-for-sale-achrafieh>

Check: [x] add to the seed   [ ] leave out   Note: New landmark: Beirut Rafic Hariri International Airport, south of Beirut. Other names: Beirut International Airport, Beirut Airport, the airport, مطار بيروت.

### beirut s main corniche

29. **Beirut’s main Corniche**: 1 listings. The model gave it as: Landmark 1.

- “Walking distance to Beirut’s main Corniche / seaside” (confidence, Manara, Beirut) <https://confidencerealestate.com/property/48416>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### bourj abi haidar

30. **Bourj Abi Haidar**: 1 listings. The model gave it as: Landmark 1.

- “luxurious furnished /sea view/New building/Bourj Abi Haidar,BEIRUT/برج أبي حيدر/REF#HB143033” (confidence, Burj Abi Haidar, Beirut) <https://confidencerealestate.com/property/51979>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### bourj hammoud highway waterfront

31. **Bourj Hammoud Highway Waterfront**: 1 listings. The model gave it as: Landmark 1.

- “Prime commercial office space of 350 SQM located directly on the Bourj Hammoud Highway Waterfront” (confidence, Borj Hammoud, Metn) <https://confidencerealestate.com/property/49510>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### bristol

32. **Bristol**: 1 listings. The model gave it as: Project 1.

- “Prime location in Hamra (Bristol)” (confidence, Hamra, Beirut) <https://confidencerealestate.com/property/51030>

Check: [ ] add to the seed   [x] leave out   Note: An area of Hamra named after a hotel; a place here.

### bshara al khoury statue

33. **bshara al khoury statue**: 1 listings. The model gave it as: Landmark 1.

- “The project is located in the middle of al basta, few meters from Solidere and bshara al khoury statue.” (isold, Burj Abi Haidar, Beirut) <https://www.isoldrealestate.com/real-estate/property/38142-apartment-for-sale-burj-abi-haidar>

Check: [ ] add to the seed   [x] leave out   Note: A statue; one listing.

### burj hamoud

34. **Burj Hamoud**: 1 listings. The model gave it as: Landmark 2.

- “SHOP FOR RENT, TWO FACADES, BURJ HAMOUD-METN, برج حمود” (confidence, Borj Hammoud, Metn) <https://confidencerealestate.com/property/46665>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### carcas beirut

35. **Carcas-Beirut**: 1 listings. The model gave it as: Landmark 1.

- “Prime Location” (confidence, Caracas, Beirut) <https://confidencerealestate.com/property/51284>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### carré d or

36. **Carré D'or**: 1 listings. The model gave it as: Landmark 1.

- “Apartment with a terrace in Carré D'or Ashrafieh/الأشرفية” (confidence, Achrafieh, Beirut) <https://confidencerealestate.com/property/3569>

Check: [ ] add to the seed   [x] leave out   Note: A neighbourhood of Achrafieh, not one point.

### champville

37. **champville**: 1 listings. The model gave it as: Landmark 1.

- “near champville” (isold, Dik El Mehdi, Metn) <https://www.isoldrealestate.com/real-estate/property/49406-apartment-for-rent-dik-el-mehdi>

Check: [x] add to the seed   [ ] leave out   Note: New landmark (school): College des Freres Champville, Dik El Mehdi, Metn.

### cheka highway

38. **Cheka Highway**: 1 listings. The model gave it as: Landmark 1.

- “Shop for Rent on Cheka Highway” (confidence, Chekka, Batroun) <https://confidencerealestate.com/property/38938>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### chekka el koura highway

39. **Chekka El Koura Highway**: 1 listings. The model gave it as: Landmark 1.

- “on the Chekka El Koura Highway” (confidence, Chekka, Batroun) <https://confidencerealestate.com/property/52243>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### city s main roads restaurants shops and daily conveniences

40. **city’s main roads, restaurants, shops, and daily conveniences**: 1 listings. The model gave it as: Landmark 1.

- “easy access to the city’s main roads, restaurants, shops, and daily conveniences” (confidence, Achrafieh, Beirut) <https://confidencerealestate.com/property/42648>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### club central

41. **Club Central**: 1 listings. The model gave it as: Landmark 1.

- “next to Club Central in Jounieh” (confidence, Jounieh, Keserwan) <https://confidencerealestate.com/property/46514>

Check: [ ] add to the seed   [x] leave out   Note: Cannot be placed with certainty.

### cndl school

42. **CNDL school**: 1 listings. The model gave it as: Landmark 1.

- “Easy access location near CNDL school, zouk mosbeh.” (confidence, Zouk Mosbeh, Keserwan) <https://confidencerealestate.com/property/52572>

Check: [x] add to the seed   [ ] leave out   Note: New landmark (school): College Notre-Dame de Louaize (CNDL), Zouk Mosbeh, Keserwan.

### corniche el mazraa

43. **Corniche El Mazraa**: 1 listings. The model gave it as: Landmark 2.

- “Corniche El Mazraa” (confidence, Mazraa, Beirut) <https://confidencerealestate.com/property/49745>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### dawhet aramoun

44. **Dawhet Aramoun**: 1 listings. The model gave it as: Landmark 1.

- “located in a convenient area of Dawhet Aramoun with easy access to main roads and nearby amenities” (confidence, Dawhet Aaramoun, Aley) <https://confidencerealestate.com/property/49531>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### dior

45. **Dior**: 1 listings. The model gave it as: Landmark 1.

- “having parallel proximity to Dior” (confidence, Downtown, Beirut) <https://confidencerealestate.com/property/48695>

Check: [ ] add to the seed   [x] leave out   Note: A shop.

### dt

46. **dt**: 1 listings. The model gave it as: Landmark 1.

- “and dt.” (confidence, Gemmayzeh, Beirut) <https://confidencerealestate.com/property/38932>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### edl

47. **EDL**: 1 listings. The model gave it as: Landmark 1.

- “Achrafieh near EDL” (isold, Achrafieh, Beirut) <https://www.isoldrealestate.com/real-estate/property/49395-office-for-rent-achrafieh>

Check: [x] add to the seed   [ ] leave out   Note: New landmark: Electricite du Liban head office (EDL), Mar Mikhael, Beirut. Only for listings in Beirut.

### emile lahoud highway

48. **Emile Lahoud Highway**: 1 listings. The model gave it as: Landmark 1.

- “strategic position just off Emile Lahoud Highway ensures quick access to Beirut Downtown” (isold, Sin El Fil, Metn) <https://www.isoldrealestate.com/real-estate/property/47944-office-for-rent-sin-el-fil>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### fakra club

49. **Fakra Club**: 1 listings. The model gave it as: Landmark 1.

- “Villa is 5 mins away from Fakra Club” (isold, Kfardebian, Keserwan) <https://www.isoldrealestate.com/real-estate/property/33779-villa-for-rent-kfardebian>

Check: [x] add to the seed   [ ] leave out   Note: Same thing as "faqra club" above: one entry.

### faraya mzar

50. **Faraya Mzar**: 1 listings. The model gave it as: Landmark 1.

- “Located just 2 min away from Faraya Mzar” (isold, Kfardebian, Keserwan) <https://www.isoldrealestate.com/real-estate/property/40038-chalet-for-rent-kfardebian>

Check: [x] add to the seed   [ ] leave out   Note: New landmark: Mzaar ski resort, Kfardebian, Keserwan. Other names: Faraya Mzar, Mzaar.

### faytroun

51. **Faytroun**: 1 listings. The model gave it as: Landmark 1.

- “Chalet for rent in Faytroun” (confidence, Faitroun, Keserwan) <https://confidencerealestate.com/property/45709>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### foch str

52. **Foch Str**: 1 listings. The model gave it as: Landmark 1.

- “in a prime location right next to foch str,allenby str and place d'etoile” (confidence, Downtown, Beirut) <https://confidencerealestate.com/property/43864>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### gemayze

53. **Gemayze**: 1 listings. The model gave it as: Landmark 1.

- “walking distance from Gemayze and Mar Mikhael” (confidence, Saifi, Beirut) <https://confidencerealestate.com/property/39931>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### gemmeyzeh

54. **Gemmeyzeh**: 1 listings. The model gave it as: Landmark 1.

- “a charming neighborhood at a 5-min walking distance from key areas like Gemmeyzeh, Monot & Downtown.” (isold, Achrafieh, Beirut) <https://www.isoldrealestate.com/real-estate/property/51711-apartment-for-rent-achrafieh>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### general security

55. **General Security**: 1 listings. The model gave it as: Landmark 1.

- “Located in Adlieh, near General Security” (confidence, Adlieh, Beirut) <https://confidencerealestate.com/property/50682>

Check: [x] add to the seed   [ ] leave out   Note: New landmark: General Security head office, Adlieh, Beirut. Other name: الأمن العام. Only for listings in Beirut.

### grand chalet

56. **grand chalet**: 1 listings. The model gave it as: Landmark 1.

- “-New luxurious building near the lake facing the ski pistil, one walking min to the grand chalet,” (isold, Zaarour, Metn) <https://www.isoldrealestate.com/real-estate/property/44505-chalet-for-rent-zaarour>

Check: [ ] add to the seed   [x] leave out   Note: One listing; cannot be identified.

### halat sur mer

57. **Halat Sur Mer**: 1 listings. The model gave it as: Project 1.

- “located in Halat Sur Mer” (confidence, Halat, Jbeil) <https://confidencerealestate.com/property/51036>

Check: [x] add to the seed   [ ] leave out   Note: New project: Halat sur Mer resort, Halat, Jbeil.

### horsh garden

58. **Horsh garden**: 1 listings. The model gave it as: Landmark 1.

- “It’s minutes away from the main road and Horsh garden.” (confidence, Beirut, Beirut) <https://confidencerealestate.com/property/51764>

Check: [x] add to the seed   [ ] leave out   Note: New landmark (park): Horsh Beirut. Other names: Horsh garden, حرش بيروت. Only for listings in Beirut.

### ichkhanian bakery

59. **Ichkhanian Bakery**: 1 listings. The model gave it as: Landmark 1.

- “Ideally located facing Ichkhanian Bakery” (confidence, Zalka, Metn) <https://confidencerealestate.com/property/52473>

Check: [ ] add to the seed   [x] leave out   Note: A shop.

### joshua farm

60. **Joshua Farm**: 1 listings. The model gave it as: Landmark 1.

- “easy access to Joshua Farm” (confidence, Mazraat Yachouh, Metn) <https://confidencerealestate.com/property/50889>

Check: [ ] add to the seed   [x] leave out   Note: A translation of the locality Mazraat Yachouh.

### jounieh bay

61. **Jounieh Bay**: 1 listings. The model gave it as: Landmark 1.

- “Jounieh Bay” (confidence, Tabarja, Keserwan) <https://confidencerealestate.com/property/50700>

Check: [ ] add to the seed   [x] leave out   Note: A bay, not a point.

### kfarhbab

62. **Kfarhbab**: 1 listings. The model gave it as: Landmark 1.

- “تقع في منطقة متنامية ذات تدفق مستمر” (confidence, Kfar Hbab, Keserwan) <https://confidencerealestate.com/property/42180>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### los reyes

63. **Los Reyes**: 1 listings. The model gave it as: Landmark 1.

- “*3 Minutes away from Los Reyes and The Ridge” (isold, Laqlouq, Jbeil) <https://www.isoldrealestate.com/real-estate/property/52857-castle-for-rent-laqlouq>

Check: [ ] add to the seed   [x] leave out   Note: One listing; a venue I cannot place with certainty.

### maarad

64. **Maarad**: 1 listings. The model gave it as: Landmark 1.

- “Prime location in Tripoli – Maarad” (confidence, Other in Tripoli, Tripoli) <https://confidencerealestate.com/property/51669>

Check: [ ] add to the seed   [x] leave out   Note: An area of Tripoli (the fair grounds), a place.

### macdonald

65. **Macdonald**: 1 listings. The model gave it as: Landmark 1.

- “في موقع رئيسي بالقرب من ماكدونالد” (confidence, Kaslik, Keserwan) <https://confidencerealestate.com/property/48755>

Check: [ ] add to the seed   [x] leave out   Note: A shop.

### mar mechael

66. **mar mechael**: 1 listings. The model gave it as: Landmark 1.

- “A furnished 80 m2 apartment for rent in Rmeil close to mar mechael area” (isold, Rmeil, Beirut) <https://www.isoldrealestate.com/real-estate/property/49438-apartment-for-rent-rmeil>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### mar takla square

67. **Mar Takla Square**: 1 listings. The model gave it as: Landmark 1.

- “Located in the heart of Hazmieh, just 1 minute from Mar Takla Square” (confidence, Hazmieh, Baabda) <https://confidencerealestate.com/property/50479>

Check: [ ] add to the seed   [x] leave out   Note: Mar Takla is the locality.

### mariott

68. **Mariott**: 1 listings. The model gave it as: Landmark 1.

- “jnah, mariott/الجناح REF#HU131416” (confidence, Jnah, Beirut) <https://confidencerealestate.com/property/37737>

Check: [x] add to the seed   [ ] leave out   Note: Not new: another spelling of marriott-jnah.

### martakla hazmiyeh

69. **Martakla/Hazmiyeh**: 1 listings. The model gave it as: Landmark 1.

- “Prime Location” (isold, Mar Takla, Baabda) <https://www.isoldrealestate.com/real-estate/property/49125-apartment-for-rent-mar-takla>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### mejdlaya

70. **Mejdlaya**: 1 listings. The model gave it as: Landmark 1.

- “located in a strategic and popular area” (confidence, Majdalaya, Zgharta) <https://confidencerealestate.com/property/33123>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### metn express highway

71. **Metn express highway**: 1 listings. The model gave it as: Landmark 1.

- “Its quick access via the Metn express highway” (isold, Beit Misk, Metn) <https://www.isoldrealestate.com/real-estate/property/33571-apartment-for-rent-beit-misk>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### minet hosn

72. **Minet hosn**: 1 listings. The model gave it as: Landmark 2.

- “Minet hosn, Beirut/مينت حسن” (confidence, Other in Beirut, Beirut) <https://confidencerealestate.com/property/43065>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### naccach metn

73. **NACCACH-METN**: 1 listings. The model gave it as: Landmark 1.

- “Prime location” (confidence, Naccache, Metn) <https://confidencerealestate.com/property/49940>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### naher el mot

74. **Naher El Mot**: 1 listings. The model gave it as: Landmark 1.

- “A 100 m2 store for rent in Jdaideh -Naher El Mot-Super Prime Location” (isold, Jdeideh, Metn) <https://www.isoldrealestate.com/real-estate/property/48287-store-for-rent-jdaide>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### nahr el mot highway

75. **Nahr el Mot Highway**: 1 listings. The model gave it as: Landmark 1.

- “Very close to Nahr el Mot Highway” (isold, Zalka, Metn) <https://www.isoldrealestate.com/real-estate/property/41671-store-for-rent-zalka>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### new sehaile

76. **New Sehaile**: 1 listings. The model gave it as: Landmark 1.

- “Situated in a prestigious, private yet highly accessible district of New Sehaile” (confidence, Sehayleh, Keserwan) <https://confidencerealestate.com/property/43744>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### new sehayle

77. **New Sehayle**: 1 listings. The model gave it as: Landmark 1.

- “prime location” (confidence, Sehayleh, Keserwan) <https://confidencerealestate.com/property/35513>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### nour square

78. **Nour square**: 1 listings. The model gave it as: Landmark 1.

- “Looking for a professional office in Tripoli Nour square” (confidence, Other in Tripoli, Tripoli) <https://confidencerealestate.com/property/50436>

Check: [x] add to the seed   [ ] leave out   Note: New landmark (square): Nour Square (Abdul Hamid Karami Square), Tripoli.

### ouyoun el simane

79. **Ouyoun El Simane**: 1 listings. The model gave it as: Project 1.

- “Located within a prestigious project in Ouyoun El Simane, Kfardebian” (pbm, Kfardebian, Keserwan) <https://pbm-leb.com/en/property/87089568>

Check: [ ] add to the seed   [x] leave out   Note: A place (Ouyoun El Simane).

### palace of justice

80. **Palace of Justice**: 1 listings. The model gave it as: Landmark 1.

- “The office is conveniently located near the Real Estate Registry, government offices, and the Palace of Justice.” (confidence, Jounieh, Keserwan) <https://confidencerealestate.com/property/49433>

Check: [ ] add to the seed   [x] leave out   Note: Jounieh has one and Beirut has one; one listing.

### patek philippe

81. **Patek Philippe**: 1 listings. The model gave it as: Landmark 1.

- “sharing immediate frontage with high-end brands like Patek Philippe” (confidence, Downtown, Beirut) <https://confidencerealestate.com/property/48695>

Check: [ ] add to the seed   [x] leave out   Note: A shop.

### place d etoile

82. **Place d'Etoile**: 1 listings. The model gave it as: Landmark 1.

- “in a prime location right next to foch str,allenby str and place d'etoile” (confidence, Downtown, Beirut) <https://confidencerealestate.com/property/43864>

Check: [x] add to the seed   [ ] leave out   Note: New landmark (square): Place de l'Etoile (Nejmeh Square), Downtown, Beirut. Other names: Place d'Etoile, ساحة النجمة.

### port of beirut highway

83. **Port of Beirut highway**: 1 listings. The model gave it as: Landmark 1.

- “Just seconds from the Port of Beirut highway” (confidence, Mar Mkhayel, Beirut) <https://confidencerealestate.com/property/51941>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### ramleh al baydah

84. **Ramleh Al Baydah**: 1 listings. The model gave it as: Project 1.

- “254 SQM sea view commercial space for rent in Ramleh Al Baydah.” (confidence, Ramlet el Bayda, Beirut) <https://confidencerealestate.com/property/33886>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### real estate registry

85. **Real Estate Registry**: 1 listings. The model gave it as: Landmark 1.

- “The office is conveniently located near the Real Estate Registry, government offices, and the Palace of Justice.” (confidence, Jounieh, Keserwan) <https://confidencerealestate.com/property/49433>

Check: [ ] add to the seed   [x] leave out   Note: An office, one listing.

### redrock

86. **Redrock**: 1 listings. The model gave it as: Landmark 1.

- “The well-known "Redrock" is located few meters away” (isold, Bqaatouta, Keserwan) <https://www.isoldrealestate.com/real-estate/property/45614-land-for-rent-bqaatouta>

Check: [ ] add to the seed   [x] leave out   Note: One listing; cannot be identified.

### reifoun square

87. **Reifoun square**: 1 listings. The model gave it as: Landmark 1.

- “just seconds away from the famous Reifoun square” (confidence, Klayaat, Keserwan) <https://confidencerealestate.com/property/43450>

Check: [ ] add to the seed   [x] leave out   Note: One listing; the village centre, a place.

### riad al solh

88. **Riad Al Solh**: 1 listings. The model gave it as: Landmark 1.

- “Location: Riad Al Solh, Beirut Downtown.” (confidence, Downtown, Beirut) <https://confidencerealestate.com/property/37949>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### rouche main street

89. **Rouche Main Street**: 1 listings. The model gave it as: Landmark 1.

- “One min away from Rouche Main Street, Hamra and Verdun.” (confidence, Sakiet al janzeer, Beirut) <https://confidencerealestate.com/property/51790>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### saint sauveur

90. **Saint Sauveur**: 1 listings. The model gave it as: Landmark 1.

- “Very close to the National Museum, the French Embassy, and close to schools (Grand Lycée franco-Libanais and Saint Sauveur).” (isold, Badaro, Beirut) <https://www.isoldrealestate.com/real-estate/property/28852-apartment-for-rent-badaro>

Check: [ ] add to the seed   [x] leave out   Note: A school named in one listing; cannot be placed with certainty.

### sami el solh highway

91. **Sami El Solh Highway**: 1 listings. The model gave it as: Landmark 1.

- “A great commercial investment opportunity in Badaro, near Sami El Solh Highway.” (confidence, Badaro, Beirut) <https://confidencerealestate.com/property/51713>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### sanayeh garden

92. **Sanayeh Garden**: 1 listings. The model gave it as: Landmark 1.

- “located near Sanayeh Garden” (confidence, Sanayeh, Beirut) <https://confidencerealestate.com/property/48480>

Check: [x] add to the seed   [ ] leave out   Note: New landmark (park): Sanayeh Garden, Sanayeh, Beirut. "Sanayeh" alone is the neighbourhood.

### sawary resort

93. **Sawary resort**: 1 listings. The model gave it as: Project 1.

- “Chalet located inside the premium Sawary resort Direct pool and beach access” (confidence, Batroun Town, Batroun) <https://confidencerealestate.com/property/43253>

Check: [x] add to the seed   [ ] leave out   Note: New project: Sawary Resort, Batroun.

### siwar beach resort

94. **siwar beach Resort**: 1 listings. The model gave it as: Landmark 1.

- “Experience the ultimate summer getaway at siwar beach Resort .” (confidence, Zouk Mosbeh, Keserwan) <https://confidencerealestate.com/property/7386>

Check: [x] add to the seed   [ ] leave out   Note: New project: Siwar Beach Resort, Zouk Mosbeh, Keserwan. Other name: siwar resort.

### siwar resort

95. **siwar resort**: 1 listings. The model gave it as: Landmark 1.

- “Chalet FOR RENT in siwar resort zouk mosbeh/ذوق مصبح REF#MZ106951” (confidence, Zouk Mosbeh, Keserwan) <https://confidencerealestate.com/property/7386>

Check: [x] add to the seed   [ ] leave out   Note: Same thing as "siwar beach Resort" above: one entry.

### spinney s

96. **Spinney’s**: 1 listings. The model gave it as: Landmark 1.

- “ABC shopping mall and Spinney’s on opposite side of Main Street of Waterfront City,” (isold, Dbayeh, Metn) <https://www.isoldrealestate.com/real-estate/property/25668-apartment-for-rent-dbaye>

Check: [x] add to the seed   [ ] leave out   Note: New landmark (mall kind): Spinneys Dbayeh, in Dbayeh, Metn. Only for listings in Dbayeh.

### stories starbucks

97. **Stories & Starbucks**: 1 listings. The model gave it as: Landmark 1.

- “Near Stories & Starbucks” (isold, Zalka, Metn) <https://www.isoldrealestate.com/real-estate/property/52809-office-for-rent-zalka>

Check: [ ] add to the seed   [x] leave out   Note: Shops.

### stories zalka

98. **Stories Zalka**: 1 listings. The model gave it as: Landmark 1.

- “just steps away from Stories Zalka and only 1 minute from the highway” (confidence, Zalka, Metn) <https://confidencerealestate.com/property/42740>

Check: [ ] add to the seed   [x] leave out   Note: A shop.

### swiss butter

99. **Swiss Butter**: 1 listings. The model gave it as: Landmark 1.

- “مقابل مطعم Swiss Butter المعروف” (confidence, Mar Mkhayel, Beirut) <https://confidencerealestate.com/property/50311>

Check: [ ] add to the seed   [x] leave out   Note: A restaurant.

### syoufi achrafieh

100. **Syoufi-Achrafieh**: 1 listings. The model gave it as: Landmark 1.

- “Prime Location” (isold, Sioufi, Beirut) <https://www.isoldrealestate.com/real-estate/property/44932-apartment-for-rent-sioufi>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### the ridge

101. **The Ridge**: 1 listings. The model gave it as: Landmark 1.

- “*3 Minutes away from Los Reyes and The Ridge” (isold, Laqlouq, Jbeil) <https://www.isoldrealestate.com/real-estate/property/52857-castle-for-rent-laqlouq>

Check: [ ] add to the seed   [x] leave out   Note: One listing; a venue I cannot place with certainty.

### vendôme stairs

102. **Vendôme Stairs**: 1 listings. The model gave it as: Landmark 1.

- “Located in a prime location in Rmeil, directly above Vendôme Stairs” (confidence, Achrafieh, Beirut) <https://confidencerealestate.com/property/51878>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### zaitunay bay

103. **Zaitunay Bay**: 1 listings. The model gave it as: Landmark 1.

- “Just steps away from Beirut Souks, Gemmayzeh’s finest dining, and the waterfront at Zaitunay Bay” (confidence, Saifi, Beirut) <https://confidencerealestate.com/property/40385>

Check: [x] add to the seed   [ ] leave out   Note: New landmark: Zaitunay Bay, Beirut waterfront. Other name: زيتونة باي. The places table has "Zaytuna bay" as a locality: a listing in it is in the place.

### zone c1

104. **Zone C1**: 1 listings. The model gave it as: Project 1.

- “situated within Zone C1” (pbm, Ballouneh, Keserwan) <https://pbm-leb.com/en/property/87133292>

Check: [ ] add to the seed   [x] leave out   Note: A zoning class, not a project.

### ابراج السكنيه الفاخره

105. **ال أبراج السكنية الفاخرة**: 1 listings. The model gave it as: Landmark 1.

- “يقع هذا المحل على مسافة قريبة سيرًا على الأقدام من الأبراج السكنية الفاخرة” (confidence, Downtown, Beirut) <https://confidencerealestate.com/property/39709>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### ابي نصر السوق العتيق

106. **أبي نصر السوق العتيق**: 1 listings. The model gave it as: Landmark 1.

- “ملاحظة: العقار ليس موجوداً على شارع أبي نصر السوق العتيق، لكنه يبعد خطوات قليلة جداً عن الشارع.” (confidence, Jounieh, Keserwan) <https://confidencerealestate.com/property/47218>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### احد ارقي القصور في بيروت

107. **أحد أرقى القصور في بيروت**: 1 listings. The model gave it as: Landmark 1.

- “إطلالة على أحد أرقى القصور في بيروت” (confidence, Achrafieh, Beirut) <https://confidencerealestate.com/property/45624>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### اسواق جبيل القديمه

108. **أسواق جبيل القديمة**: 1 listings. The model gave it as: Landmark 1.

- “من السوبر ماركت والصيدليات الكبرى إلى سحر أسواق جبيل القديمة” (confidence, Jbeil Town, Jbeil) <https://confidencerealestate.com/property/41546>

Check: [x] add to the seed   [ ] leave out   Note: Not new: another name of jbeil-old-souk.

### امن العام

109. **الأمن العام**: 1 listings. The model gave it as: Landmark 1.

- “يقع في منطقة العدلية بالقرب من الأمن العام” (confidence, Adlieh, Beirut) <https://confidencerealestate.com/property/50682>

Check: [x] add to the seed   [ ] leave out   Note: Same thing as "General Security" above: one entry.

### اهم المرافق والخدمات

110. **أهم المرافق والخدمات**: 1 listings. The model gave it as: Landmark 1.

- “على مسافة قصيرة بالسيارة من أهم المرافق والخدمات” (confidence, Mtayleb, Metn) <https://confidencerealestate.com/property/48506>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### ايه بي سي

111. **إيه بي سي**: 1 listings. The model gave it as: Landmark 1.

- “العنوان: بيروت - فردان (بالقرب من "إيه بي سي" فردان)” (confidence, Verdun, Beirut) <https://confidencerealestate.com/property/51886>

Check: [x] add to the seed   [ ] leave out   Note: Not new: another name of ABC, for the three ABC entries with their limits.

### بلات جبيل

112. **بلات، جبيل**: 1 listings. The model gave it as: Landmark 1.

- “الموقع: بلاط، جبيل (مجمع آمن/Gated Community)” (confidence, Blat, Jbeil) <https://confidencerealestate.com/property/45989>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### بلوزا اهدن

113. **بلوزا – إهدن**: 1 listings. The model gave it as: Landmark 1.

- “إحدى أجمل الوجهات الجبلية في شمال لبنان، حيث الطبيعة الساحرة والهدوء والإطلالات الخلابة.” (confidence, Ehden, Zgharta) <https://confidencerealestate.com/property/42139>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### بيروت النابضه

114. **بيروت النابضة**: 1 listings. The model gave it as: Landmark 1.

- “في أسواق بيروت” (confidence, Downtown, Beirut) <https://confidencerealestate.com/property/38308>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### بيروت سوكس

115. **بيروت سوكس**: 1 listings. The model gave it as: Landmark 1.

- “يبعد خطوات قليلة عن بيروت سوكس، وأفضل مطاعم الجميزة، والواجهة البحرية في زيتونة باي” (confidence, Saifi, Beirut) <https://confidencerealestate.com/property/40385>

Check: [x] add to the seed   [ ] leave out   Note: Not new: another name of beirut-souks.

### جامعه العربيه

116. **الجامعة العربية**: 1 listings. The model gave it as: Landmark 2.

- “موقع مميز – على مسافة قريبة سيرًا من الجامعة العربية” (confidence, Tariq el Jdideh, Beirut) <https://confidencerealestate.com/property/47842>

Check: [x] add to the seed   [ ] leave out   Note: Not new: another name of bau-beirut.

### جميزيه

117. **جميزيه**: 1 listings. The model gave it as: Landmark 1.

- “موقع لا يهزم: على بعد ثوان فقط من طريق ميناء بيروت السريع وحوالي 5 دقائق من مار ميخائيل وجميزيه والأشرفية ووسط مدينة بيروت.” (confidence, Mar Mkhayel, Beirut) <https://confidencerealestate.com/property/51941>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### خدمات والمرافق في فردان

118. **الخدمات والمرافق في فردان**: 1 listings. The model gave it as: Landmark 1.

- “موقع استراتيجي بجوار كافة الخدمات والمرافق في فردان.” (confidence, Verdun, Beirut) <https://confidencerealestate.com/property/50349>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### سد

119. **السد**: 1 listings. The model gave it as: Landmark 1.

- “قرب” (pbm, Jdeideh, Metn) <https://pbm-leb.com/ar/property/87219587>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### شارع الكزدوره

120. **شارع الكزدورة**: 1 listings. The model gave it as: Landmark 1.

- “في منطقة طرابلس الميناء المعروف بالقرب من شارع الكزدورة” (confidence, Other in Tripoli, Tripoli) <https://confidencerealestate.com/property/39124>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### شارع هادي غير نافذ

121. **شارع هادئ غير نافذ**: 1 listings. The model gave it as: Landmark 1.

- “ضمن شارع هادئ غير نافذ” (confidence, Fatqa, Keserwan) <https://confidencerealestate.com/property/52340>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### شويفات العمروسيه

122. **الشويفات العمروسية**: 1 listings. The model gave it as: Landmark 1.

- “موقع حيوية وممتاز في الشويفات العمروسية” (confidence, Choueifat, Aley) <https://confidencerealestate.com/property/50502>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### صرба

123. **صرба**: 1 listings. The model gave it as: Landmark 1.

- “قرب” (pbm, no place) <https://pbm-leb.com/ar/property/87072005>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### صيفي فيلج

124. **صيفي فيلج**: 1 listings. The model gave it as: Landmark 1.

- “والمعروف بهدوئه وأناقة محيطه وسهولة التنقّل مشياً على الأقدام” (confidence, Saifi, Beirut) <https://confidencerealestate.com/property/39931>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### طريق الساحلي

125. **الطريق الساحلي**: 1 listings. The model gave it as: Landmark 1.

- “يقع هذا المبنى التجاري الفاخر على بُعد دقيقة واحدة فقط من الطريق الساحلي” (confidence, Halat, Jbeil) <https://confidencerealestate.com/property/45510>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### طريق جونيه الساحلي السريع

126. **طريق جونيه الساحلي السريع**: 1 listings. The model gave it as: Landmark 1.

- “يقع مباشرة على طريق جونيه الساحلي السريع” (confidence, Jounieh, Keserwan) <https://confidencerealestate.com/property/43871>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### طريق عام عمشيت

127. **طريق عام عمشيت**: 1 listings. The model gave it as: Landmark 1.

- “تقع هذه الأرض المتميزة، التي تبلغ مساحتها 2,945 متراً مربعاً، مباشرةً على طريق عام عمشيت” (confidence, Aamchit, Jbeil) <https://confidencerealestate.com/property/51817>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### فندق كومودور

128. **فندق كومودور**: 1 listings. The model gave it as: Landmark 1.

- “بالقرب من فندق كومودور، الحمرا، بيروت” (confidence, Hamra, Beirut) <https://confidencerealestate.com/property/50785>

Check: [x] add to the seed   [ ] leave out   Note: Not new: another name of commodore-hotel.

### فوش النبي

129. **فوش – ألنبي**: 1 listings. The model gave it as: Landmark 1.

- “يُعرف الشارع باحتضانه لعلامات تجارية فاخرة وعالمية، على غرار شوارع التسوق الراقية في المدن العالمية. وقد شهد ممر فوش – ألنبي التجاري وجود العديد من العلامات الفاخرة التي تستقطب زبائن من ذوي القدرة الشرائية العالية.” (confidence, Downtown, Beirut) <https://confidencerealestate.com/property/40227>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### قريه الصيفي

130. **قرية الصيفي**: 1 listings. The model gave it as: Landmark 1.

- “تقع بالقرب من: قرية الصيفي – راقية، هادئة، وقابلة للمشي” (confidence, Downtown, Beirut) <https://confidencerealestate.com/property/38923>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### مار ميخاييل

131. **مار ميخائيل**: 1 listings. The model gave it as: Landmark 1.

- “موقع لا يهزم: على بعد ثوان فقط من طريق ميناء بيروت السريع وحوالي 5 دقائق من مار ميخائيل وجميزيه والأشرفية ووسط مدينة بيروت.” (confidence, Mar Mkhayel, Beirut) <https://confidencerealestate.com/property/51941>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### مدارس والجامعات

132. **المدارس والجامعات**: 1 listings. The model gave it as: Landmark 1.

- “موقع استراتيجي بنصف بيروت، قريبة من المدارس والجامعات!” (confidence, Batrakieh, Beirut) <https://confidencerealestate.com/property/49905>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### مرافق والخدمات

133. **المرافق والخدمات**: 1 listings. The model gave it as: Landmark 1.

- “مع سهولة الوصول إلى المرافق والخدمات القريبة” (confidence, Mar Takla, Baabda) <https://confidencerealestate.com/property/52202>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### مرافق والخدمات الاساسيه

134. **المرافق والخدمات الأساسية**: 1 listings. The model gave it as: Landmark 1.

- “البقاء بالقرب من المرافق والخدمات الأساسية” (confidence, Other in Zgharta, Zgharta) <https://confidencerealestate.com/property/41797>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### مركز المدينه

135. **مركز المدينة**: 1 listings. The model gave it as: Landmark 1.

- “موقع مثالي مع وصول سهل من جميع المناطق وإلى مركز المدينة والمناطق المحيطة” (confidence, Other in Beirut, Beirut) <https://confidencerealestate.com/property/43065>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### منتجعات الشاطييه

136. **المنتجعات الشاطئية**: 1 listings. The model gave it as: Landmark 1.

- “المنتجعات الشاطئية القريبة” (confidence, Jbeil Town, Jbeil) <https://confidencerealestate.com/property/41546>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### منطقه التجاريه المركزيه في بيروت

137. **المنطقة التجارية المركزية في بيروت**: 1 listings. The model gave it as: Landmark 1.

- “تتميز بقربها من المنطقة التجارية المركزية في بيروت، والمتاجر، والمصارف، والمؤسسات القانونية والمالية.” (confidence, Downtown, Beirut) <https://confidencerealestate.com/property/44179>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

### نادي زعرور

138. **نادي زعرور**: 1 listings. The model gave it as: Landmark 1.

- “أقل من دقيقة واحدة سيرا على الأقدام من محطة التزلج نادي زعرور.” (confidence, Zaarour, Metn) <https://confidencerealestate.com/property/5320>

Check: [x] add to the seed   [ ] leave out   Note: Not new: another name of zaarour-club.

### وتوستراد الساحلي

139. **الوتوستراد الساحلي**: 1 listings. The model gave it as: Landmark 1.

- “على بُعد دقيقتين فقط من الأوتوستراد الساحلي” (confidence, Bouar, Keserwan) <https://confidencerealestate.com/property/47006>

Check: [ ] add to the seed   [x] leave out   Note: A place, a street or road, or a general phrase.

## Left out by the rule

**Plain place names** (189): Mar Mikhael (12); Achrafieh (10); Downtown Beirut (10); Gemmayzeh (9); Beirut (8); Jnah (8); Gemmayze (7); Hamra (6); Jbeil (6); Batroun (5); Down Town (5); Downtown (5); Badaro (4); Bliss (4); Bourj Hammoud (4); Kaslik (4); Mar Mkhayel (4); Tabarja (4); الحازمية (4); زلقا (4); ACHRAFIEH-BEIRUT (3); BLAT-JBEIL (3); Dekwaneh (3); FAITROUN (3); Jounieh (3); Mansourieh (3); Monot (3); Sahel Alma (3); Sassine (3); Sioufi (3); Verdun (3); انطلياس (3); برمانا المتن (3); الجميزة (3); الرابية (3); منصورية (3); وسط بيروت (3); Abdel Wahab (2); Ajaltoun (2); Badaro Main Street (2); Beirut Port (2); Broumana (2); Burj Hammoud (2); Charles Malek (2); Dbayeh Highway (2); Dik El Mehdi (2); Halat-Jbeil (2); HAMRA-BEIRUT (2); Horsh Tabet (2); Jal el Dib Highway (2); JBEIL TOWN (2); JNAH-BEIRUT (2); Kfaryassine (2); Lycee (2); Manara (2); Mansourieh Highway (2); Mar Elias (2); Marfaa (2); Mirna Chalouhi highway (2); Mtayleb (2); Rizk (2); Saifi Village (2); Sanayeh (2); Zgharta (2); Zouk Mikael (2); Zouk Mosbeh (2); الأشرفية (2); برج حمود (2); بيت مري (2); بيروت (2); الجديدة- البوشرية- السد (2); المرفأ (2); مرفأ بيروت (2); Achrafieh Sursock (1); Adma w Dafnah (1); Ain El Remmaneh (1); Amioun - Kousba Main Road (1); Antelias (1); Badaro Main Road (1); Batrakieh (1); Batroun Chekka (1); Bayada (1); Bechara el Khoury (1); Beirut's cafés (1); Beirut's most sought-after neighborhoods (1); Beirut's nightlife (1); Beirut's top restaurants (1); Beirut's Vibrant Lifestyle (1); Blat (1); BLISS-BEIRUT (1); BOUAR-KESEROUAN (1); Boulevard tower (1); Bqennaya (1); Brazilia (1); Broumana and Baabdat (1); Broumana’s main restaurant road (1); Broummana (1); bsalim (1); center of Jbeil (1); central Jounieh (1); Charles Malek Avenue (1); Chouit (1); Dbaye (1); Dfouny (1); Dora Highway (1); Ehden (1); Ehden’s restaurants and attractions (1); Fanar (1); Faraya (1); Fassouh (1); Ghadir (1); Halat (1); Hazmieh (1); Hazmieh – Mar Takla (1); highway/jbeil (1); highway/jbeil/جبيل (1); jal el dib (1); JAL EL DIB-METN (1); Jbeil City (1); Jdaide (1); Jeita (1); Jounieh Coastal Highway (1); Jounieh - Jbeil coastal highway (1); Jounieh main street (1); Keserouan (1); main Dbayeh highway (1); main road of Chekka (1); MAR MKHAYEL-BEIRUT (1); MAR ROUKOZ-METN (1); Mastita (1); METN (1); Mkalles Industrial Zone (1); Monsef (1); MSAYTBEH (1); Mzaar Kfardebian (1); Nahr Ibrahim highway (1); Nasra (1); New Jnah (1); night life in gemmayze and mar mkhayel (1); nightlife (Gemmayzeh, Mar Mikhael) (1); Pasteur Street (1); Prime Verdun (1); Rabieh (1); Ramleh el Bayda (1); rawche (1); Rawche Street (1); saifi (1); Sakyet el Janzir (1); Sioufi area (1); Sodeco (1); Soho (1); Solidere (1); Spears area (1); Sursock (1); Sursok (1); Tabaris (1); Tabarja Beach (1); Tabarja – Kfaryassine (1); WADI CHAHROUR (1); Yarze (1); Zaarour (1); ZAAROUR-METN (1); أسواق جبيل (1); بلونة (1); بليس (1); الجديدة (1); جعيتا (1); جل الديب (1); الجميزة ومار مخايل (1); الجناح (1); الحمرا (1); الحمراء (1); الدكوانة (1); دورة (1); ذوق مصبح (1); ذوق مكايل (1); رأس النبع (1); زغرتا (1); زيتونة باي (1); ساحل علما (1); سن الفيل (1); سيوفي (1); شكا (1); طريق ميناء بيروت السريع (1); فنار (1); قرنة شهوان (1); كورنيش عين المريسة (1); المنصورية- المكلس- الديشونية (1); الميناء (1)

**General words** (186): highway (125); all amenities (17); all main centers (13); خدمات (13); الطريق السريع (13); main road (12); restaurants (11); الأوتوستراد (11); schools (9); beach (7); main roads (7); shops (7); universities (7); coastal highway (6); the highway (6); Autostrad (5); essential amenities (5); everything (5); sea (5); amenities (4); hospitals (4); souk (4); supermarkets (4); all amenities and major facilities (3); business districts (3); prime location (3); road (3); ski slopes (3); الشاطئ (3); الطرق الرئيسية (3); all essential amenities (2); banks (2); building (2); Calm Street (2); Commercial Centers (2); daily amenities (2); essential services (2); everyday amenities (2); hotels (2); key attractions and daily amenities (2); landmark residential tower (2); main street (2); major highways (2); Major Roads (2); Municipality (2); pharmacies (2); popular areas (2); project (2); the beach (2); الطريق الرئيسي (2); متاجر (2); المدارس (2); a beautiful building (1); a modern 1-year-old building (1); a well-known, gated commercial building (1); a well-known landmark (1); all amenities and popular touristic areas (1); all facilities (1); all major roads and amenities (1); all necessities of life (1); all the amenities (1); apartment (1); Big parking spot (1); Brand new building (1); business centers (1); cafés (1); cafés and lounges (1); ceiling (1); City (1); city access (1); clinics (1); Commercial Activities (1); commercial building (1); Commercial center (1); commercial establishments (1); commercial stores (1); courtyards (1); daily foot traffic (1); dead-end street (1); embassies (1); government offices (1); green surroundings (1); gyms (1); high-end building (1); high way (1); hospital (1); hub (1); industrial businesses (1); Industrial Zone (1); key amenities (1); key attractions (1); key commercial hubs (1); landmark buildings (1); Lobby (1); local amenities (1); local attractions and amenities (1); local schools (1); luxurious tower (1); luxury residential towers (1); main amenities (1); main centers (1); main facilities (1); main highway (1); main road of the industrial city (1); main roads and daily needs (1); main roads and services (1); major amenities (1); major services (1); Many Amenities (1); markets (1); mountain village (1); nature (1); nearby amenities (1); nearby facilities (1); Nearby Shops and Main Roads (1); new building (1); new luxurious residential building (1); officers (1); offices (1); Old Souk (1); old souks (1); other commercial shops (1); padel courts (1); parking lots (1); pharmacies and supermarkets (1); playgrounds (1); pool (1); pools (1); popular retail stores (1); public parking area (1); public utilities (1); renowned business center (1); reputable schools (1); residential and commercial hubs (1); residential buildings (1); residential project (1); Restaurant (1); Restaurant Street (1); roundabout (1); sandy shore (1); Schools, Hospitals & Shopping Centers (1); Sea Front (1); Seaside (1); seaside road (1); Services (1); Shopping mall (1); shore (1); strategic location (1); students (1); suburb (1); surrounding neighborhoods (1); swimming pool level (1); the sea (1); the shore (1); the ski slopes (1); the souk (1); touristic popular areas (1); Town (1); University (1); Vital Amenities (1); well-known local businesses (1); workplaces (1); workshops (1); الأنشطة التجارية (1); البنوك (1); الجامعات (1); الجامعة (1); جميع الخدمات (1); الشارع الرئيسي (1); الطرق السريعة الرئيسية ووسائل النقل (1); طرق رئيسية (1); الطريق العام (1); عيادات (1); الكورنيش (1); الكورنيش البحري (1); المتاجر الكبرى (السوبر ماركت) (1); المحلات (1); المراكز التجارية المحيطة (1); المراكز الرئيسية (1); المستشفيات (1); المطاعم وأماكن السهر (1); مقاهي (1); المكاتب (1); مكان الإقامة (1); منحدرات التزلج (1); منطقة أعمال حيوية (1)

**Already in the seed under the other type** (13): Aquamarina (2, seed entry `aqua-marina`); Aqua Marina (1, seed entry `aqua-marina`); Aqua marina 2 (1, seed entry `aqua-marina`); Boulevard Heights (1, seed entry `boulevard-heights`); Jnah Spinneys (1, seed entry `spinneys-jnah`); Jounieh City Center (1, seed entry `city-centre-beirut`); kaslik samaya (1, seed entry `samaya`); Malibu Bay Resort (1, seed entry `malibu-bay`); Qubic square center (1, seed entry `qubic-center`); Samaya Beach Resort (1, seed entry `samaya`); Samaya kaslik (1, seed entry `samaya`); zaarour club (1, seed entry `zaarour-club`); Zaarour club Ski Station (1, seed entry `zaarour-club`)
