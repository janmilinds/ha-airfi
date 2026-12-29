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
  stopped: string;
  fault: (code: string) => string;
  boost: string;
  speedGroup: string;
  cardDescription: string;
  speed: (n: number) => string;
  boostLeft: (minutes: number) => string;
  boostMinutes: (minutes: number) => string;
  noBoost: string;
  noDevice: string;
  noFan: string;
  updateAvailable: string;
  ventilationStopped: string;
  fireRiskStop: string;
  freezeProtectionStop: string;
  fanProblem: string;
  more: string;
  moreWith: (count: number) => string;
  close: string;
  noticesTitle: string;
  noNotices: string;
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
  };
}

const en: Strings = {
  faster: "Speed up",
  slower: "Slow down",
  fireplace: "Fireplace",
  sauna: "Sauna",
  away: "Away",
  stopped: "Stopped",
  fault: (code) => `Fault ${code}`,
  boost: "Boost",
  speedGroup: "Speed",
  cardDescription: "Control the ventilation as on the device's own panel",
  speed: (n) => `Speed ${n}`,
  boostLeft: (m) => `Boost ${m} min`,
  boostMinutes: (m) => `Boost for ${m} minutes`,
  noBoost: "Boost is not available on this device",
  noDevice: "Choose an Airfi device in the card settings",
  noFan: "The device's Ventilation entity is missing or disabled",
  updateAvailable: "Update available",
  ventilationStopped: "Ventilation stopped",
  fireRiskStop: "Stopped by the fire risk alarm",
  freezeProtectionStop: "Stopped by the freeze protection",
  fanProblem: "A fan has a problem",
  more: "More",
  moreWith: (n) => `More, ${n} ${n === 1 ? "notice" : "notices"}`,
  close: "Close",
  noticesTitle: "Notices",
  noNotices: "Nothing needs attention",
  editor: {
    device: "Airfi device",
    name: "Name in the middle",
    nameHelper: "Leave empty to show the device's name.",
    top: "Upper middle slot",
    top_name: "Upper slot name",
    bottom: "Lower middle slot",
    bottom_name: "Lower slot name",
    slotHelper:
      "Lists the chosen unit's switches and sensors that are enabled: a switch turns on and off, a sensor shows its value. Fireplace function and Sauna function are disabled until you enable them on the device's page.",
    style: "Style",
    styles: { panel: "Control panel", minimal: "Minimal" },
    labels: "Button names",
    show_name: "Show the name",
    show_status: "Show the status",
    readouts: "States in the middle",
    readoutEntity: "Entity",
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
  stopped: "Pysäytetty",
  fault: (code) => `Vika ${code}`,
  boost: "Tehostus",
  speedGroup: "Nopeus",
  cardDescription: "Ohjaa ilmanvaihtoa kuten laitteen omalla ohjauspaneelilla",
  speed: (n) => `Nopeus ${n}`,
  boostLeft: (m) => `Tehostus ${m} min`,
  boostMinutes: (m) => `Tehostus ${m} minuutiksi`,
  noBoost: "Tehostus ei ole käytettävissä tällä laitteella",
  noDevice: "Valitse Airfi-laite kortin asetuksista",
  noFan: "Laitteen Ilmanvaihto-entiteetti puuttuu tai on poissa käytöstä",
  updateAvailable: "Päivitys saatavilla",
  ventilationStopped: "Ilmanvaihto pysäytetty",
  fireRiskStop: "Palovaarahälytys pysäytti puhaltimet",
  freezeProtectionStop: "Jäätymissuoja pysäytti puhaltimet",
  fanProblem: "Puhaltimessa on ongelma",
  more: "Lisää",
  moreWith: (n) => `Lisää, ${n} ${n === 1 ? "ilmoitus" : "ilmoitusta"}`,
  close: "Sulje",
  noticesTitle: "Ilmoitukset",
  noNotices: "Ei huomioitavaa",
  editor: {
    device: "Airfi-laite",
    name: "Keskellä näkyvä nimi",
    nameHelper: "Jätä tyhjäksi, niin kortti näyttää laitteen nimen.",
    top: "Ylempi keskipaikka",
    top_name: "Ylemmän keskipaikan nimi",
    bottom: "Alempi keskipaikka",
    bottom_name: "Alemman keskipaikan nimi",
    slotHelper:
      "Listassa ovat valitun laitteen käytössä olevat kytkimet ja anturit: kytkin kytketään päälle ja pois, anturista näytetään arvo. Takkatoiminto ja Saunatoiminto ovat poissa käytöstä, kunnes otat ne käyttöön laitteen sivulla.",
    style: "Tyyli",
    styles: { panel: "Ohjauspaneeli", minimal: "Minimalistinen" },
    labels: "Painikkeiden nimet",
    show_name: "Näytä nimi",
    show_status: "Näytä tila",
    readouts: "Keskellä näytettävät tilat",
    readoutEntity: "Entiteetti",
  },
};

const sv: Strings = {
  faster: "Öka hastigheten",
  slower: "Sänk hastigheten",
  fireplace: "Eldstad",
  sauna: "Bastu",
  away: "Borta",
  stopped: "Stoppad",
  fault: (code) => `Fel ${code}`,
  boost: "Forcering",
  speedGroup: "Hastighet",
  cardDescription: "Styr ventilationen som från enhetens egen panel",
  speed: (n) => `Hastighet ${n}`,
  boostLeft: (m) => `Forcering ${m} min`,
  boostMinutes: (m) => `Forcering i ${m} minuter`,
  noBoost: "Forcering är inte tillgänglig på den här enheten",
  noDevice: "Välj en Airfi-enhet i kortets inställningar",
  noFan: "Enhetens entitet Ventilation saknas eller är inaktiverad",
  updateAvailable: "Uppdatering tillgänglig",
  ventilationStopped: "Ventilationen är stoppad",
  fireRiskStop: "Stoppad av brandrisklarmet",
  freezeProtectionStop: "Stoppad av frostvakten",
  fanProblem: "En fläkt har ett problem",
  more: "Mer",
  moreWith: (n) => `Mer, ${n} ${n === 1 ? "avisering" : "aviseringar"}`,
  close: "Stäng",
  noticesTitle: "Aviseringar",
  noNotices: "Inget behöver åtgärdas",
  editor: {
    device: "Airfi-enhet",
    name: "Namn i mitten",
    nameHelper: "Lämna tomt för att visa enhetens namn.",
    top: "Övre mittplats",
    top_name: "Namn i övre mittplatsen",
    bottom: "Nedre mittplats",
    bottom_name: "Namn i nedre mittplatsen",
    slotHelper:
      "Listan visar den valda enhetens brytare och sensorer som är aktiverade: en brytare slås på och av, en sensor visar sitt värde. Braständningsfunktion och Bastufunktion är inaktiverade tills du aktiverar dem på enhetens sida.",
    style: "Stil",
    styles: { panel: "Kontrollpanel", minimal: "Minimalistisk" },
    labels: "Knappnamn",
    show_name: "Visa namnet",
    show_status: "Visa statusen",
    readouts: "Tillstånd i mitten",
    readoutEntity: "Entitet",
  },
};

const pl: Strings = {
  faster: "Zwiększ prędkość",
  slower: "Zmniejsz prędkość",
  fireplace: "Kominek",
  sauna: "Sauna",
  away: "Poza domem",
  stopped: "Zatrzymana",
  fault: (code) => `Usterka ${code}`,
  boost: "Wzmocnienie",
  speedGroup: "Prędkość",
  cardDescription: "Steruj wentylacją jak z panelu urządzenia",
  speed: (n) => `Prędkość ${n}`,
  boostLeft: (m) => `Wzmocnienie ${m} min`,
  boostMinutes: (m) => `Wzmocnienie przez ${m} minut`,
  noBoost: "Wzmocnienie nie jest dostępne na tym urządzeniu",
  noDevice: "Wybierz urządzenie Airfi w ustawieniach karty",
  noFan: "Brakuje encji Wentylacja tego urządzenia lub jest ona wyłączona",
  updateAvailable: "Dostępna aktualizacja",
  ventilationStopped: "Wentylacja zatrzymana",
  fireRiskStop: "Zatrzymana przez alarm zagrożenia pożarem",
  freezeProtectionStop: "Zatrzymana przez funkcję przeciwzamrożeniową",
  fanProblem: "Problem z wentylatorem",
  more: "Więcej",
  moreWith: (n) => `Więcej, powiadomienia: ${n}`,
  close: "Zamknij",
  noticesTitle: "Powiadomienia",
  noNotices: "Nic nie wymaga uwagi",
  editor: {
    device: "Urządzenie Airfi",
    name: "Nazwa na środku",
    nameHelper: "Pozostaw puste, aby pokazać nazwę urządzenia.",
    top: "Górne miejsce środkowe",
    top_name: "Nazwa górnego miejsca",
    bottom: "Dolne miejsce środkowe",
    bottom_name: "Nazwa dolnego miejsca",
    slotHelper:
      "Lista zawiera włączone przełączniki i czujniki wybranego urządzenia: przełącznik włącza i wyłącza, czujnik pokazuje swoją wartość. Funkcja kominka i Funkcja sauny są wyłączone, dopóki nie włączysz ich na stronie urządzenia.",
    style: "Styl",
    styles: { panel: "Panel sterowania", minimal: "Minimalistyczny" },
    labels: "Nazwy przycisków",
    show_name: "Pokaż nazwę",
    show_status: "Pokaż stan",
    readouts: "Stany na środku",
    readoutEntity: "Encja",
  },
};

const STRINGS: Record<string, Strings> = { en, fi, sv, pl };

export function strings(language: string | undefined): Strings {
  const base = (language ?? "en").split("-")[0];
  return STRINGS[base] ?? en;
}
