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
  updateAvailable: string;
  ventilationStopped: string;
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
    show_notices: string;
    noticesHelper: string;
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
  stopped: "Stopped",
  fault: (code) => `Fault ${code}`,
  boost: "Boost",
  speedGroup: "Speed",
  cardDescription: "Control the ventilation as on the device's own panel",
  speed: (n) => `Speed ${n}`,
  boostLeft: (m) => `Boost ${m} min`,
  boostMinutes: (m) => `Boost for ${m} minutes`,
  noBoost: "This device does not support boost",
  noDevice: "Choose an Airfi device in the card settings",
  updateAvailable: "Update available",
  ventilationStopped: "Ventilation stopped",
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
      "Lists the chosen unit's switches and sensors that are enabled: a switch turns on and off, a sensor shows its value. Fireplace function, Sauna function and Boosted cooling are disabled until you enable them on the device's page.",
    style: "Style",
    styles: { panel: "Control panel", minimal: "Minimal" },
    labels: "Button names",
    show_name: "Show the name",
    show_status: "Show the status",
    show_notices: "Show faults in the status",
    noticesHelper: "Names a fault that leaves the ventilation running in place of the status. Every notice is behind the key in the top corner.",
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
  stopped: "Pysäytetty",
  fault: (code) => `Vika ${code}`,
  boost: "Tehostus",
  speedGroup: "Nopeus",
  cardDescription: "Ohjaa ilmanvaihtoa kuten laitteen omalla ohjauspaneelilla",
  speed: (n) => `Nopeus ${n}`,
  boostLeft: (m) => `Tehostus ${m} min`,
  boostMinutes: (m) => `Tehostus ${m} minuutiksi`,
  noBoost: "Tämä laite ei tue tehostusta",
  noDevice: "Valitse Airfi-laite kortin asetuksista",
  updateAvailable: "Päivitys saatavilla",
  ventilationStopped: "Ilmanvaihto pysäytetty",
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
      "Listassa ovat valitun laitteen käytössä olevat kytkimet ja anturit: kytkin kytketään päälle ja pois, anturista näytetään arvo. Takkatoiminto, Saunatoiminto ja Tehostettu viilennys ovat poissa käytöstä, kunnes otat ne käyttöön laitteen sivulla.",
    style: "Tyyli",
    styles: { panel: "Ohjauspaneeli", minimal: "Minimalistinen" },
    labels: "Painikkeiden nimet",
    show_name: "Näytä nimi",
    show_status: "Näytä tila",
    show_notices: "Näytä viat tilassa",
    noticesHelper: "Näyttää tilan paikalla vian, jonka aikana ilmanvaihto jatkuu. Kaikki ilmoitukset ovat yläkulman painikkeen takana.",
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
  stopped: "Stoppad",
  fault: (code) => `Fel ${code}`,
  boost: "Forcering",
  speedGroup: "Hastighet",
  cardDescription: "Styr ventilationen som från enhetens egen panel",
  speed: (n) => `Hastighet ${n}`,
  boostLeft: (m) => `Forcering ${m} min`,
  boostMinutes: (m) => `Forcering i ${m} minuter`,
  noBoost: "Den här enheten stöder inte forcering",
  noDevice: "Välj en Airfi-enhet i kortets inställningar",
  updateAvailable: "Uppdatering tillgänglig",
  ventilationStopped: "Ventilationen är stoppad",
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
      "Listan visar den valda enhetens brytare och sensorer som är aktiverade: en brytare slås på och av, en sensor visar sitt värde. Braständningsfunktion, Bastufunktion och Förbättrad kylning är inaktiverade tills du aktiverar dem på enhetens sida.",
    style: "Stil",
    styles: { panel: "Kontrollpanel", minimal: "Minimalistisk" },
    labels: "Knappnamn",
    show_name: "Visa namnet",
    show_status: "Visa statusen",
    show_notices: "Visa fel i statusen",
    noticesHelper: "Visar i stället för statusen ett fel som låter ventilationen fortsätta. Alla aviseringar finns bakom knappen i det övre hörnet.",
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
  stopped: "Zatrzymana",
  fault: (code) => `Usterka ${code}`,
  boost: "Wzmocnienie",
  speedGroup: "Prędkość",
  cardDescription: "Steruj wentylacją jak z panelu urządzenia",
  speed: (n) => `Prędkość ${n}`,
  boostLeft: (m) => `Wzmocnienie ${m} min`,
  boostMinutes: (m) => `Wzmocnienie przez ${m} minut`,
  noBoost: "To urządzenie nie obsługuje wzmocnienia",
  noDevice: "Wybierz urządzenie Airfi w ustawieniach karty",
  updateAvailable: "Dostępna aktualizacja",
  ventilationStopped: "Wentylacja zatrzymana",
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
      "Lista zawiera włączone przełączniki i czujniki wybranego urządzenia: przełącznik włącza i wyłącza, czujnik pokazuje swoją wartość. Funkcja kominka, Funkcja sauny i Wzmocnione chłodzenie są wyłączone, dopóki nie włączysz ich na stronie urządzenia.",
    style: "Styl",
    styles: { panel: "Panel sterowania", minimal: "Minimalistyczny" },
    labels: "Nazwy przycisków",
    show_name: "Pokaż nazwę",
    show_status: "Pokaż stan",
    show_notices: "Pokaż usterki w stanie",
    noticesHelper: "Zamiast stanu pokazuje usterkę, przy której wentylacja nadal działa. Wszystkie powiadomienia są pod przyciskiem w górnym rogu.",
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
