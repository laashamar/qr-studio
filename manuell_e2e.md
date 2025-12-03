# **Manuell E2E Testprotokoll for v1.0 Release**

Formål: Verifisere at hele applikasjonsflyten fungerer som forventet fra en brukers perspektiv.
Tester: Deg selv (eller en kollega).
Tidsestimat: 5-10 minutter.

## **1\. Oppstart og Innstillinger**

* \[ \] **Clean Start:** Slett (eller gi nytt navn til) config.ini / settings-filen for å simulere en ny installasjon.
* \[ \] **Start Appen:** Kjør python \-m src.main. Appen skal starte uten feilmeldinger i terminalen.
* \[ \] **Setup Wizard:** Siden dette er en "ny" start, skal Setup Wizard dukke opp.
  * Velg et land.
  * Fullfør wizarden.
* \[ \] **Verifiser:** Sjekk at appen husker valget ved neste omstart (hvis du lukker og åpner igjen).

## **2\. QR Generator (Fanen "Generate QR")**

* \[ \] **Enkel Tekst:** Skriv "Test 123" i tekstfeltet. Sjekk at QR-koden i preview oppdateres.
* \[ \] **Wi-Fi:** Velg "Wi-Fi Network" fra listen.
  * Fyll ut SSID: TestNet, Passord: 12345678\.
  * Trykk OK. Sjekk at preview oppdateres.
  * Klikk på "Summary"-teksten for å redigere. Endre kryptering til "WPA3". Sjekk at endringen reflekteres.
* \[ \] **Lagring:** Trykk "Save QR Code".
  * Velg PNG. Lagre som test\_wifi.png på Skrivebordet.
  * Sjekk at filen faktisk ble opprettet og kan åpnes i en bildeviser.
  * Gjenta for SVG (test\_wifi.svg). Sjekk at den kan åpnes i nettleser.

## **3\. Bilde-leser (Fanen "Open Image File")**

* \[ \] **Last inn fil:** Gå til "Open Image File".
* \[ \] **Velg PNG:** Åpne test\_wifi.png som du nettopp lagde.
* \[ \] **Resultat:**
  * Sjekk at bildet vises i preview.
  * Sjekk at teksten i "Detected Content" starter med WIFI:.
* \[ \] **Kopier:** Trykk "Copy to Clipboard". Lim inn i Notisblokk for å verifisere.

## **4\. Kamera (Fanen "Read QR (Camera)")**

* \[ \] **Start:** Gå til "Read QR". Trykk "Start Camera".
* \[ \] **Feed:** Sjekk at du ser deg selv / rommet (videofeed).
* \[ \] **Deteksjon:** Hold opp en QR-kode (f.eks. på mobilen din).
  * Sjekk at en grønn boks tegnes rundt koden i videobildet.
  * Sjekk at innholdet dukker opp i tekstfeltet til høyre.
* \[ \] **Robusthet (Viktig\!):**
  * Mens kameraet kjører, trekk ut USB-kabelen (hvis eksternt kamera) eller dekk til linsen.
  * Appen skal *ikke* krasje. Den bør ide
