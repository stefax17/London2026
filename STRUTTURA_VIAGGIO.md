# Pagina di viaggio di gruppo: struttura riutilizzabile

Promemoria della pagina usata per Londra (4–7 dicembre 2026, due famiglie, 8 persone), da riprendere per i prossimi viaggi. La pagina è stata tolta a viaggio concluso: qui c'è solo come era fatta e cosa ha funzionato.

## Principi
- **Una sola pagina web** (`index.html`, tutto dentro: HTML, CSS, JS), pubblicata con GitHub Pages e condivisa con un link su WhatsApp. Chi la apre non deve registrarsi.
- **Anonima**: niente nomi (solo iniziali), niente indirizzo dell'alloggio, niente codici di prenotazione o QR. I biglietti stanno in una cartella Google Drive condivisa solo con le email del gruppo; sulla pagina c'è solo il link alla cartella.
- **Dati condivisi** (spunte, voti, proposte) in un Google Sheet tramite una web app Apps Script.
- **Mobile first**, tema chiaro e scuro, nessuna libreria tranne Leaflet per la mappa.

## Sezioni (nell'ordine della pagina)
1. **Home (hero)**: titolo, date, conto alla rovescia, riquadro di stato.
   - Prima del viaggio: stato delle votazioni (chi ha votato, chi manca).
   - Dopo la scelta: "Prenotazioni: X su Y" con i pulsanti delle prenotazioni mancanti, più "Altri preparativi: X su Y".
   - Pulsante "🎟️ Biglietti (Drive privato)".
2. **Programma**: legenda colori, un riquadro per giorno con:
   - righe ora + cosa fare, con pallino rosso (pagato, non saltare), giallo (prenotato), verde (gratis, si può saltare); spostamenti e voli senza colore;
   - link "→ cosa vedere" verso la scheda del museo;
   - nota del giorno (chi c'è, avvisi);
   - riquadro "Dove mangiare" (pasto, proposta, alternativa, con i ♥ ricevuti).
   - Sotto, in una sezione richiudibile, le proposte di itinerario votate all'inizio.
3. **Musei: cosa vedere**: una scheda per museo con imperdibili (sala/piano), percorso con tempi, "se avanza tempo", sale chiuse, consigli pratici, mappa PDF caricata sul sito.
4. **Logistica**: voli per famiglia con lo stato del controllo automatico, come arrivare dall'aeroporto a casa, alloggio (check-in/check-out, fermata più comoda), fatti utili (buio, meteo).
5. **Consigli utili**: soldi (pagare in valuta locale, bancomat, carte), souvenir, spesa, rimborso Oyster, ecc.
6. **Checklist condivisa**: gruppi Prenotazioni, Documenti e controlli, Soldi e trasporti, Valigia. Voci con titolo breve per la home, nota, link opzionale; voci "per famiglia" con due caselle.
7. **Dove mangiare**: schede dei ristoranti con tipo, prezzo, zona, ♥ e link alla mappa.
8. **Cose da vedere** (richiudibile): schede attrazioni con foto da Wikipedia, categoria, priorità, prezzi adulto/ragazzo, voti ♥ e una ★ "irrinunciabile" a testa, proposte libere del gruppo.
9. **Classifica** (richiudibile): attrazioni ordinate per voti, con le iniziali di chi ha votato.
10. **Mappa** (Leaflet + OpenStreetMap): filtri Tutte / Votate / Irrinunciabili / Ristoranti / Aeroporti / un giorno.
    - Nella mappa di un giorno: tappe numerate, tratti colorati per mezzo (metro, treno, piedi, battello, bus), cena come tappa gialla, pulsante "Mostra i ristoranti del giorno" (che non cambia lo zoom).
    - Aeroporti: treno fino al cambio (simbolo ⇄), poi metro fino a casa.

## Flusso usato con il gruppo
1. Dati base: date, voli, persone (iniziali), alloggio (solo zona).
2. Ognuno vota le attrazioni (♥ e una ★) e i ristoranti; si possono proporre attrazioni nuove.
3. Proposte di itinerario (anche in versione low budget) e voto del programma.
4. Programma scelto nel dettaglio, prenotazioni in checklist, controllo generale di fattibilità (orari, aperture, distanze, cosa succede se si fa tardi).
5. Ultima settimana: controllo automatico giornaliero dei voli con card verde o rossa sulla pagina.
6. Durante il viaggio: aggiornamenti al volo (voli cancellati, giorni scambiati, prenotazioni tolte).

## Parti tecniche
- **Archivio condiviso**: Google Sheet + Apps Script pubblicato come web app ("Esegui come: Me", "Accesso: Chiunque").
  - `GET ?action=get` restituisce tutto; `GET ?action=set&key=...&value=...&person=...&desc=...` scrive una riga.
  - Chiavi: `chk|<voce>[|M o B]` spunte, `like|<id>|<iniziali>` ♥, `must|<iniziali>` ★, `sug|<id>` proposte, `chk|plan|<iniziali>` voto del programma.
  - Controlli: formato della chiave e delle iniziali, lunghezza massima, protezione dalle formule, `LockService`.
- **La pagina**: legge l'archivio ogni 20 secondi, scrive subito in modo ottimistico, selettore "Chi sei?" con le iniziali.
- **Controllo voli**: script Python giornaliero (routine pianificata) che confronta il calendario Ryanair, FlightStats e FlightAware e scrive `voli.json`.
  - Attenzione ai falsi allarmi: ultimo giorno della finestra di FlightStats ancora vuoto, voli già partiti.
  - Molti siti (British Museum, Flightradar24, Flightera, British Airways) bloccano le letture automatiche.
- **Posizioni sulla mappa**: verificate con OpenStreetMap (Nominatim), non a memoria.
- **Rete dell'ambiente cloud**: ogni sito da leggere va aggiunto agli Allowed domains.

## Lezioni utili
- Chiedere subito la fermata vera più vicina all'alloggio (a Londra era Latimer Road, non Notting Hill Gate).
- Verificare gli orari ufficiali delle cerimonie e delle sale (per esempio la Sunday Parade e le sale chiuse il venerdì sera) e i giorni di chiusura dei negozi.
- Per i musei: slot gratuiti prenotati, pranzo al sacco, mappe PDF sul sito.
- Domande al gruppo una per volta, con risposte a scelta.
