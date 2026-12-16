"""
Arendusandmete filmid: päris filmid, mis olid 16.12.2026 Apollo Kino ja
Cinamon Kosmose kavas või peagi linastumas.

Pealkiri, pikkus, vanusepiirang, Eesti esilinastus, plakat ja treiler on Apollo
Kino avalikust filmide nimekirjast (https://www.apollokino.ee/xml/Events/).
Kirjeldused on kirjutatud ise.

Plakatid kuuluvad filmide levitajatele. Reposse neid ei kopeerita, leht näitab
neid Apollo serverist. Kui plakat sealt kaob, näitab leht halli kasti pealkirjaga
(frontend/src/components/FilmPoster.vue).
"""

from datetime import date

POSTERS = "https://mcswebsites.blob.core.windows.net/1013/"
TRAILERS = "https://www.youtube.com/watch?v="

# (pealkiri, kirjeldus, pikkus minutites, vanusepiirang, keel, žanrid,
#  esilinastus Eestis, esiletõstetud, plakat, treiler)
MOVIES = [
    # Kavas nii Apollos kui ka Cinamon Kosmoses
    (
        "Näljamängud. Lõikuspäeva päikesetõus",
        "Panem 24 aastat enne esimese filmi sündmusi: algab 50. Näljamängude lõikuspäeva hommik.",
        158, "MS-12", "inglise", ["Märul", "Seiklus", "Fantaasia"], date(2026, 11, 20), True,
        "Event_10078/portrait_medium/HungerGamesSOTR_B1Capitol_EE_Preview.jpg", "gWJDPc-zqv0",
    ),
    (
        "Metsik hobu üheksa",
        "Aastakümneid CIA-s töötanud agenti hakkavad vaevama süümepiinad kõige pärast, mida ta on teinud.",
        116, "K-14", "inglise", ["Draama", "Komöödia", "Põnevus"], date(2026, 12, 4), False,
        "Event_10198/portrait_medium/WH9-2592x3840GG.jpg", "2GBH8K4Lrw4",
    ),
    (
        "Billie ja võlumaailm",
        "Teismeline Billie avastab endas maagilised võimed ja satub kodusest eeslinnast nõidade maailma.",
        110, "PERE", "eesti", ["Animatsioon", "Seiklus", "Fantaasia", "Perefilm"], date(2026, 11, 25), False,
        "Event_10292/portrait_medium/Hexed_2592x3840fixed.jpg", "vOtBG4aOs7g",
    ),
    (
        "Metsik süda",
        "Pärast lennuõnnetust peavad erivägede ohvitser ja tema teenistuskoer Alaska kõnnumaal ellu jääma.",
        101, "K-12", "inglise", ["Draama", "Seiklus"], date(2026, 9, 25), False,
        "Event_10289/portrait_medium/HeartOfTheBeast_2592x3840.jpg", "oGZYFTPSpM8",
    ),
    (
        "Kolenunnu",
        "Maailma kõige koledam ja nunnum koer unistab koertenäitusest ja päris oma kodust.",
        85, "PERE", "eesti", ["Animatsioon", "Perefilm"], date(2026, 11, 20), False,
        "Event_10364/portrait_medium/2595_3840(1).jpg", "ewQGWOMvW70",
    ),
    (
        "Mina olen Rocky",
        "Tõestisündinud lugu sellest, kuidas tundmatu näitleja Sylvester Stallone võitles oma filmi eest.",
        128, "MS-12", "inglise", ["Draama"], date(2026, 12, 11), True,
        "Event_10359/portrait_medium/IPlayRocky_EE_2000x3000.jpg", "CPZ2GjNLpuA",
    ),
    (
        "Jõuluvana töökoda",
        "Marija kiri jõuluvanale läheb kaduma, seega asub tüdruk koos isa ja vanaemaga töökoda otsima.",
        73, "PERE", "eesti", ["Animatsioon", "Perefilm"], date(2026, 12, 11), False,
        "Event_10402/portrait_medium/Eventposter_2592x3840.jpg", "yhmjJv6D32E",
    ),
    (
        "Punutud õnn",
        "Külas põlatud kalanaine laseb korvipunujal endale abikaasa valmistada.",
        105, "K-14", "inglise", ["Komöödia", "Romantika", "Fantaasia"], date(2026, 12, 11), False,
        "Event_10336/portrait_medium/Wicker_EE_US_Apollo_EPstr_2592x3840.jpg", "SKouhtgNpaY",
    ),
    # Ainult Apollo nimekirjas
    (
        "Tasujad: Doktor Doomi sünd",
        "Kolme universumi kangelased liiguvad kokkupõrke poole ohuga, millesarnast nad pole varem näinud.",
        151, "MS-12", "inglise", ["Märul", "Ulme", "Seiklus"], date(2026, 12, 17), True,
        "Event_10103/portrait_medium/Avengers-Doomsday-2592x3840.jpg", "2JL7Ed1fqHM",
    ),
    (
        "Düün: kolmas osa",
        "Ligi kaks kümnendit pärast võimuhaaramist peab keiser Paul Atreides oma valitsusaja tagajärgedega silmitsi seisma.",
        150, "MS-12", "inglise", ["Ulme", "Seiklus", "Fantaasia"], date(2026, 12, 18), True,
        "Event_10189/portrait_medium/EE_DUNE3_VERT_STANDOFF_2764x4096_INTL.jpg", "8q7nHhEMr8o",
    ),
    (
        "Kohtumine miniaga",
        "Henry Focker otsustab abielluda naisega, kes on tema täielik vastand, ja perekonnas algab kaos.",
        105, "MS-12", "inglise", ["Komöödia", "Romantika"], date(2026, 11, 27), False,
        "Event_10106/portrait_medium/Focker-In-Law-ee-2592x3840.jpg", "oYyb9Tw12pw",
    ),
    (
        "Jõulumadin 2",
        "Jõuluvana unustab jõulude tõelise tähenduse ja leiab end ise pahade nimekirjast.",
        110, "K-14", "inglise", ["Komöödia", "Märul"], date(2026, 12, 4), False,
        "Event_10341/portrait_medium/ViolentNight2-2592x3840.jpg", "BlyAhxYPvZ0",
    ),
    (
        "Scrooge'i jõulud",
        "Uus ekraniseering Dickensi „Jõululaulust”: jõule vihkavat ihnuskoid külastavad kolm vaimu.",
        115, "MS-12", "inglise", ["Fantaasia"], date(2026, 11, 13), False,
        "Event_10330/portrait_medium/Ebenezer_2592x3840.jpg", "Vi9Q8GXs-T0",
    ),
    (
        "Asterix. Nuubia kuningriik",
        "Gallid muutuvad kogemata lasteks ning Asterix ja Obelix sõidavad Nuubiasse vastumürki otsima.",
        86, "PERE", "eesti", ["Animatsioon", "Perefilm"], date(2026, 12, 11), False,
        "Event_10385/portrait_medium/Asterix_TKON_EE_Apollo_EPstr_2592x3840.jpg", "HeUHsVKVGtU",
    ),
    (
        "Seatapp",
        "Kogenematu veterinaarametnik saabub enne jõule Lõuna-Eesti külla kahtlast seakatku juhtumit uurima.",
        104, "MS-12", "eesti", ["Komöödia"], date(2026, 9, 25), False,
        "Event_10279/portrait_medium/Seatapp_Poster_CUT_2592x3840px.jpg", "XcSY1tMKOpU",
    ),
    (
        "Mind ei ole sinuta",
        "Saatuslik sündmus viib kokku kaks võõrdunud õde ja toob päevavalgele nende saladused.",
        95, "K-12", "eesti", ["Põnevus"], date(2026, 11, 27), False,
        "Event_10280/portrait_medium/MindEiOleSinuta_EE_Apollo_EPstr_2592x3840POFF.jpg", "bc4dwkBrZrs",
    ),
    (
        "Polaarrebane - Njálla",
        "Dokumentaalfilm noore polaarrebase teekonnast Fennoskandia mägedest Barentsi mere rannikule.",
        63, "L", "eesti", ["Dokumentaal"], date(2026, 12, 4), False,
        "Event_10382/portrait_medium/Polaarrebane_1350x2000-digi.jpg", "_rDGYEZhMGs",
    ),
    (
        "Angry Birds: Kurjad linnud - 3. film",
        "Kuri lind peab korraga hakkama saama isadusega ja päästma maailma.",
        98, "PERE", "eesti", ["Animatsioon", "Perefilm"], date(2026, 12, 23), False,
        "Event_10303/portrait_medium/AngryBirds3-2592x3840.jpg", "FxW2wJX85Z0",
    ),
    (
        "Jumanji. Avatud maailm",
        "Märuliseikluste sarja viimane osa, peaosades Dwayne Johnson, Kevin Hart, Jack Black ja Karen Gillan.",
        121, "MS-12", "inglise", ["Komöödia", "Märul", "Seiklus"], date(2026, 12, 25), True,
        "Event_10335/portrait_medium/Jumanji3_EE_Totem_Apollo_EPstr_2592x3840.jpg", "Nxf-uO1dfI8",
    ),
    (
        "Libahunt",
        "Robert Eggersi õudusfilm pühendumusest, hukatusest ja inimeses peituvast kurjusest.",
        120, "K-16", "inglise", ["Õudus"], date(2027, 1, 1), False,
        "Event_10328/portrait_medium/Werwulf-2592x3840.jpg", "6RdxeKQIJ3s",
    ),
    (
        "Uustulnuk",
        "Õde ja vend elavad Šotimaa lähedal kahekesi väikesaarel, kuni ametnik tuleb neid sealt välja tõstma.",
        102, "MS-12", "inglise", ["Komöödia", "Draama"], date(2026, 12, 25), False,
        "Event_10754/portrait_medium/Incomer_2592x3840.jpg", "0EKz5GumaoM",
    ),
    (
        "Armastatu",
        "Kuulus režissöör kutsub oma filmi peaossa tütre, kellega ta on aastaid tagasi suhted katkestanud.",
        135, "MS-12", "hispaania", ["Draama"], date(2026, 12, 25), False,
        "Event_10749/portrait_medium/ARMASTATU____2592x3840.jpg", "IcsXodr9J18",
    ),
    (
        "Trollipoiss Krussi",
        "Ulakas trollipoiss hiilib koos õega koopast välja, et näha, milline on elu maa peal.",
        78, "PERE", "eesti", ["Animatsioon", "Perefilm"], date(2027, 1, 1), False,
        "Event_10722/portrait_medium/CurlyBurly_EE_Apollo_EPstr_2592x3840.jpg", "Y0u9wVOSBXo",
    ),
    (
        "Võlumets",
        "Prue läheb Portlandi lähedal metsa oma röövitud venda otsima ja leiab eest võlumaailma.",
        131, "MS-6", "eesti", ["Animatsioon", "Seiklus", "Fantaasia"], date(2027, 1, 8), False,
        "Event_10614/portrait_medium/Wildwood_EE_Apollo_EPstr_2592x3840.jpg", "joQV-0qX40Y",
    ),
]
