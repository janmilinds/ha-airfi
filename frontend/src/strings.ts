/** The card's own text in every language the integration is translated into. */

interface Strings {
  faster: string;
  slower: string;
  /** What a screen reader says for the speed keys, where the visible name is too short to stand alone. */
  fasterSpoken?: string;
  slowerSpoken?: string;
  fireplace: string;
  sauna: string;
  away: string;
  boost: string;
  speedGroup: string;
  cardDescription: string;
  speed: (n: number) => string;
  boostLeft: (minutes: number) => string;
  boostMinutes: (minutes: number) => string;
  noBoost: string;
  noDevice: string;
  editor: {
    device: string;
    name: string;
    nameHelper: string;
    top: string;
    top_name: string;
    bottom: string;
    bottom_name: string;
    slotHelper: string;
    style: string;
    styles: Record<"panel" | "minimal", string>;
    labels: string;
    show_name: string;
    show_status: string;
    readouts: string;
    readoutEntity: string;
    readoutName: string;
  };
}

const en: Strings = {
  faster: "Speed up",
  slower: "Slow down",
  fireplace: "Fireplace",
  sauna: "Sauna",
  away: "Away",
  boost: "Boost",
  speedGroup: "Speed",
  cardDescription: "Control the ventilation as on the device's own panel",
  speed: (n) => `Speed ${n}`,
  boostLeft: (m) => `Boost ${m} min`,
  boostMinutes: (m) => `Boost for ${m} minutes`,
  noBoost: "This device does not support boost",
  noDevice: "Choose an Airfi device in the card settings",
  editor: {
    device: "Airfi device",
    name: "Name in the middle",
    nameHelper: "Leave empty to show the device's name.",
    top: "Upper middle slot",
    top_name: "Upper slot name",
    bottom: "Lower middle slot",
    bottom_name: "Lower slot name",
    slotHelper:
      "Lists the chosen unit's switches and sensors that are enabled: a switch turns on and off, a sensor shows its value. Fireplace function, Sauna function and Boosted cooling are disabled until you enable them on the device's page.",
    style: "Style",
    styles: { panel: "Control panel", minimal: "Minimal" },
    labels: "Button names",
    show_name: "Show the name",
    show_status: "Show the status",
    readouts: "States in the middle",
    readoutEntity: "Entity",
    readoutName: "Name",
  },
};

const fi: Strings = {
  faster: "Lisää",
  slower: "Vähennä",
  fasterSpoken: "Lisää nopeutta",
  slowerSpoken: "Vähennä nopeutta",
  fireplace: "Takka",
  sauna: "Sauna",
  away: "Poissa",
  boost: "Tehostus",
  speedGroup: "Nopeus",
  cardDescription: "Ohjaa ilmanvaihtoa kuten laitteen omalla ohjauspaneelilla",
  speed: (n) => `Nopeus ${n}`,
  boostLeft: (m) => `Tehostus ${m} min`,
  boostMinutes: (m) => `Tehostus ${m} minuutiksi`,
  noBoost: "Tämä laite ei tue tehostusta",
  noDevice: "Valitse Airfi-laite kortin asetuksista",
  editor: {
    device: "Airfi-laite",
    name: "Keskellä näkyvä nimi",
    nameHelper: "Jätä tyhjäksi, niin kortti näyttää laitteen nimen.",
    top: "Ylempi keskipaikka",
    top_name: "Ylemmän keskipaikan nimi",
    bottom: "Alempi keskipaikka",
    bottom_name: "Alemman keskipaikan nimi",
    slotHelper:
      "Listassa ovat valitun laitteen käytössä olevat kytkimet ja anturit: kytkin kytketään päälle ja pois, anturista näytetään arvo. Takkatoiminto, Saunatoiminto ja Tehostettu viilennys ovat poissa käytöstä, kunnes otat ne käyttöön laitteen sivulla.",
    style: "Tyyli",
    styles: { panel: "Ohjauspaneeli", minimal: "Minimalistinen" },
    labels: "Painikkeiden nimet",
    show_name: "Näytä nimi",
    show_status: "Näytä tila",
    readouts: "Keskellä näytettävät tilat",
    readoutEntity: "Entiteetti",
    readoutName: "Nimi",
  },
};

const sv: Strings = {
  faster: "Öka hastigheten",
  slower: "Sänk hastigheten",
  fireplace: "Eldstad",
  sauna: "Bastu",
  away: "Borta",
  boost: "Forcering",
  speedGroup: "Hastighet",
  cardDescription: "Styr ventilationen som från enhetens egen panel",
  speed: (n) => `Hastighet ${n}`,
  boostLeft: (m) => `Forcering ${m} min`,
  boostMinutes: (m) => `Forcering i ${m} minuter`,
  noBoost: "Den här enheten stöder inte forcering",
  noDevice: "Välj en Airfi-enhet i kortets inställningar",
  editor: {
    device: "Airfi-enhet",
    name: "Namn i mitten",
    nameHelper: "Lämna tomt för att visa enhetens namn.",
    top: "Övre mittplats",
    top_name: "Namn i övre mittplatsen",
    bottom: "Nedre mittplats",
    bottom_name: "Namn i nedre mittplatsen",
    slotHelper:
      "Listan visar den valda enhetens brytare och sensorer som är aktiverade: en brytare slås på och av, en sensor visar sitt värde. Braständningsfunktion, Bastufunktion och Förbättrad kylning är inaktiverade tills du aktiverar dem på enhetens sida.",
    style: "Stil",
    styles: { panel: "Kontrollpanel", minimal: "Minimalistisk" },
    labels: "Knappnamn",
    show_name: "Visa namnet",
    show_status: "Visa statusen",
    readouts: "Tillstånd i mitten",
    readoutEntity: "Entitet",
    readoutName: "Namn",
  },
};

const pl: Strings = {
  faster: "Zwiększ prędkość",
  slower: "Zmniejsz prędkość",
  fireplace: "Kominek",
  sauna: "Sauna",
  away: "Poza domem",
  boost: "Intensywna wentylacja",
  speedGroup: "Prędkość",
  cardDescription: "Steruj wentylacją jak z panelu urządzenia",
  speed: (n) => `Prędkość ${n}`,
  boostLeft: (m) => `Intensywna wentylacja ${m} min`,
  boostMinutes: (m) => `Intensywna wentylacja przez ${m} minut`,
  noBoost: "To urządzenie nie obsługuje intensywnej wentylacji",
  noDevice: "Wybierz urządzenie Airfi w ustawieniach karty",
  editor: {
    device: "Urządzenie Airfi",
    name: "Nazwa na środku",
    nameHelper: "Pozostaw puste, aby pokazać nazwę urządzenia.",
    top: "Górne miejsce środkowe",
    top_name: "Nazwa górnego miejsca",
    bottom: "Dolne miejsce środkowe",
    bottom_name: "Nazwa dolnego miejsca",
    slotHelper:
      "Lista zawiera włączone przełączniki i czujniki wybranego urządzenia: przełącznik włącza i wyłącza, czujnik pokazuje swoją wartość. Funkcja kominka, Funkcja sauny i Wzmocnione chłodzenie są wyłączone, dopóki nie włączysz ich na stronie urządzenia.",
    style: "Styl",
    styles: { panel: "Panel sterowania", minimal: "Minimalistyczny" },
    labels: "Nazwy przycisków",
    show_name: "Pokaż nazwę",
    show_status: "Pokaż stan",
    readouts: "Stany na środku",
    readoutEntity: "Encja",
    readoutName: "Nazwa",
  },
};

const STRINGS: Record<string, Strings> = { en, fi, sv, pl };

export function strings(language: string | undefined): Strings {
  const base = (language ?? "en").split("-")[0];
  return STRINGS[base] ?? en;
}
