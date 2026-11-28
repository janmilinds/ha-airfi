/** The card's own text in every language the integration is translated into. */

export const CENTER_ITEMS = ["name", "status", "supply", "setpoint", "extract", "outdoor", "exhaust", "humidity"] as const;
export type CenterItem = (typeof CENTER_ITEMS)[number];

interface Strings {
  faster: string;
  slower: string;
  /** What a screen reader says for the speed keys, where the visible name is too short to stand alone. */
  fasterSpoken: string;
  slowerSpoken: string;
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
    labels: string;
    center: string;
  };
  center: Record<CenterItem, string>;
  readout: Record<Exclude<CenterItem, "name" | "status">, string>;
}

const en: Strings = {
  faster: "Speed up",
  slower: "Slow down",
  fasterSpoken: "Speed up",
  slowerSpoken: "Slow down",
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
      "Lists the Airfi switches and sensors that are enabled: a switch turns on and off, a sensor shows its value. Fireplace function, Sauna function and Boosted cooling are disabled until you enable them on the device's page.",
    labels: "Button names",
    center: "Shown in the middle",
  },
  center: {
    name: "Name",
    status: "Status",
    supply: "Supply air",
    setpoint: "Supply air temperature setting",
    extract: "Extract air",
    outdoor: "Outdoor air",
    exhaust: "Exhaust air",
    humidity: "Humidity",
  },
  readout: {
    supply: "Supply",
    setpoint: "Setting",
    extract: "Extract",
    outdoor: "Outdoor",
    exhaust: "Exhaust",
    humidity: "Humidity",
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
      "Listassa ovat käytössä olevat Airfi-kytkimet ja -anturit: kytkin kytketään päälle ja pois, anturista näytetään arvo. Takkatoiminto, Saunatoiminto ja Tehostettu viilennys ovat poissa käytöstä, kunnes otat ne käyttöön laitteen sivulla.",
    labels: "Painikkeiden nimet",
    center: "Keskellä näytettävät tiedot",
  },
  center: {
    name: "Nimi",
    status: "Tila",
    supply: "Tuloilma",
    setpoint: "Tuloilman asetuslämpötila",
    extract: "Poistoilma",
    outdoor: "Ulkoilma",
    exhaust: "Jäteilma",
    humidity: "Kosteus",
  },
  readout: {
    supply: "Tuloilma",
    setpoint: "Asetus",
    extract: "Poistoilma",
    outdoor: "Ulkoilma",
    exhaust: "Jäteilma",
    humidity: "Kosteus",
  },
};

const sv: Strings = {
  faster: "Öka hastigheten",
  slower: "Sänk hastigheten",
  fasterSpoken: "Öka hastigheten",
  slowerSpoken: "Sänk hastigheten",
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
      "Listan visar de Airfi-brytare och -sensorer som är aktiverade: en brytare slås på och av, en sensor visar sitt värde. Braständningsfunktion, Bastufunktion och Förbättrad kylning är inaktiverade tills du aktiverar dem på enhetens sida.",
    labels: "Knappnamn",
    center: "Visas i mitten",
  },
  center: {
    name: "Namn",
    status: "Status",
    supply: "Tilluft",
    setpoint: "Inställd tilluftstemperatur",
    extract: "Frånluft",
    outdoor: "Uteluft",
    exhaust: "Avluft",
    humidity: "Fuktighet",
  },
  readout: {
    supply: "Tilluft",
    setpoint: "Inställt",
    extract: "Frånluft",
    outdoor: "Uteluft",
    exhaust: "Avluft",
    humidity: "Fuktighet",
  },
};

const pl: Strings = {
  faster: "Zwiększ prędkość",
  slower: "Zmniejsz prędkość",
  fasterSpoken: "Zwiększ prędkość",
  slowerSpoken: "Zmniejsz prędkość",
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
      "Lista zawiera włączone przełączniki i czujniki Airfi: przełącznik włącza i wyłącza, czujnik pokazuje swoją wartość. Funkcja kominka, Funkcja sauny i Wzmocnione chłodzenie są wyłączone, dopóki nie włączysz ich na stronie urządzenia.",
    labels: "Nazwy przycisków",
    center: "Pokazywane na środku",
  },
  center: {
    name: "Nazwa",
    status: "Stan",
    supply: "Powietrze nawiewane",
    setpoint: "Nastawa nawiewu",
    extract: "Powietrze wyciągane",
    outdoor: "Powietrze zewnętrzne",
    exhaust: "Powietrze wywiewane",
    humidity: "Wilgotność",
  },
  readout: {
    supply: "Nawiew",
    setpoint: "Nastawa",
    extract: "Wyciąg",
    outdoor: "Zewnątrz",
    exhaust: "Wywiew",
    humidity: "Wilgotność",
  },
};

const STRINGS: Record<string, Strings> = { en, fi, sv, pl };

export function strings(language: string | undefined): Strings {
  const base = (language ?? "en").split("-")[0];
  return STRINGS[base] ?? en;
}
