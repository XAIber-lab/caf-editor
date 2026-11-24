/**
 * build_user_study_form.gs -- genera il questionario dello studio utente della piattaforma.
 *
 * Il form NON si edita a mano: si edita QUESTO file e lo si riesegue. La prima cosa che fa la
 * funzione e' svuotare il modulo, quindi ogni modifica fatta nella UI di Google Forms va persa
 * alla riesecuzione. Stessa regola del resto della repo: si rigenera, non si tocca.
 *
 * Contenuto, razionale e limiti: docs/PROTOCOLLO_USER_STUDY.md.
 * Modello: scripts/build_user_study_form.gs di UnrealVisReborn (un task per funzione,
 * istruzioni passo a passo, ogni task con una risposta MISURATA, SUS verbatim).
 *
 * Come si esegue:
 *   script.google.com -> nuovo progetto -> incolla -> Esegui -> autorizza.
 *   Con FORM_ID vuoto crea un modulo nuovo e scrive l'URL nel Log esecuzione: copia l'ID
 *   qui sotto, cosi' le riesecuzioni aggiornano sempre lo stesso modulo.
 *
 * Disegno: within-subject, due sessioni per partecipante (una per condizione, baseline e caf),
 * ordine controbilanciato dal codice partecipante. Il form NON dice quale sessione e' quale:
 * parla di "Session 1" e "Session 2", e la mappa la tiene l'autore.
 *
 * VERSIONE DA 30 MINUTI (20 novembre 2026). Prima erano 45 annunciati su sei task. Tre tagli,
 * tutti dichiarati nel protocollo (sez. 2 e sez. 10):
 *   1. i tre task sulla toolbar non hanno piu' artefatti propri: Control e Fix si attaccano
 *      ai due task misurati come un passo in piu' nella sessione che mostra la toolbar
 *      (Task 1b, Task 2b), quindi una generazione a testa invece di un task intero;
 *   2. tetto alle richieste: 2 sul Task 1, 3 sul Task 2 (era 5). Il tetto va dichiarato:
 *      chi lo raggiunge in entrambe le condizioni e' un pari, non un miglioramento;
 *   3. una casella di osservazioni per sessione invece di una per task, e i Likert di
 *      chiusura che ripetevano quelli dei task sono stati tolti.
 * L'esplorazione libera (il vecchio Task 6) resta come passo facoltativo fuori dalle misure.
 *
 * REVISIONE DEL 24 NOVEMBRE 2026, dopo il primo partecipante. Tre cose, tutte sue:
 *   1. ogni task mostra una schermata dell'applicazione con i riquadri rossi sulle parti
 *      che nomina. Le immagini le fa `python form_screenshots.py` e stanno in
 *      docs/form_shots: si carica quella cartella su Drive e si mette il suo nome in
 *      SHOT_FOLDER. Con SHOT_FOLDER vuoto il modulo si costruisce lo stesso, senza;
 *   2. ogni task ha la sua casella libera, facoltativa: il dato piu' utile del primo
 *      partecipante e' arrivato da li' (il pannello Elements che non seguiva il mockup);
 *   3. il Task 3 e' spezzato in due pagine. Le domande sugli avvisi si rispondono mentre
 *      gli avvisi sono a schermo: chi riscriveva la richiesta prima di contarli non li
 *      aveva piu' davanti.
 *
 * MODULO v2 IN PRODUZIONE (24 novembre 2026):
 *   https://docs.google.com/forms/d/e/1FAIpQLScLBVHPKMNBFW5IXLVLytjw4g0yKXzQzxqvdHScyfzqoiE-Zw/viewform
 *   18 pagine a video; CONTACT vale nella copia su Apps Script, non qui. I link delle
 *   sessioni NON stanno nella descrizione: con due partecipanti nella stessa seduta sono
 *   quattro indirizzi diversi (prepara_studio.py ne fa uno per partecipante e sessione),
 *   quindi le due righe "Session N link:" restano vuote e i link si consegnano a voce o
 *   sullo schermo. Non rieseguire su questo FORM_ID dopo la prima risposta: lo
 *   svuotamento porta via anche le risposte delle domande cancellate.
 *
 * Atteso in Log esecuzione: ITEMS: 78, cioe' 55 domande piu' 6 immagini piu' 17
 * interruzioni di pagina (getItems() le conta). Se il totale non torna, contare le domande.
 */
function buildCafStudyForm() {
  var FORM_ID = '';   // vuoto = crea un modulo nuovo
  var CONTACT = 'il recapito dell autore';  // da sostituire prima di invitare
  var SHOT_FOLDER = 'caf_form_shots';  // cartella di Drive con docs/form_shots, '' = niente

  var f = FORM_ID ? FormApp.openById(FORM_ID) : FormApp.create('CAFE Evaluation');
  if (!FORM_ID) { Logger.log('FORM CREATO: ' + f.getEditUrl()); }

  var old = f.getItems();
  for (var i = old.length - 1; i >= 0; i--) { f.deleteItem(old[i]); }

  f.setTitle('CAFE Evaluation');
  f.setDescription(
    'You will run two short hands-on sessions with a tool that edits data visualization '
    + 'mockups from a natural language request, answering the questions of each task as you '
    + 'go. About 30 minutes in total.\n\n'
    + 'We sent you two links, Session 1 and Session 2, and a participant code. Use them in that '
    + 'order: the two sessions differ, and the order matters for the analysis.\n\n'
    + 'Session 1 link:\n'
    + 'Session 2 link:\n\n'
    + 'Some questions ask for something you read on screen, such as how many requests you made or '
    + 'which code a warning carries. Please report it exactly as shown, even if it surprises you: '
    + 'those readings are the data.\n\n'
    + 'Two tasks have a limit on how many requests you may send. The limit is part of the '
    + 'design: when you reach it, answer with what you have and move on.\n\n'
    + 'Please do not go back to change an earlier answer once you have seen a result.\n\n'
    + 'Questions: ' + CONTACT
  );
  f.setProgressBar(true);
  f.setCollectEmail(false);

  var AGREE = ['Strongly Agree', 'Agree', 'Disagree', 'Strongly Disagree'];
  var YESNO3 = ['Yes', 'Partly', 'No'];
  var ADHERENCE = ['Yes', 'Mostly', 'No'];
  var WORST = ['Adding new elements', 'Changing colors', 'Removing an element',
    'They are all about the same'];
  var OBS = 'Please tell us if you have any recommendations or observations.';

  function scale5(title, low, high, required) {
    f.addScaleItem().setTitle(title).setBounds(1, 5)
      .setLabels(low, high).setRequired(required !== false);
  }
  function agree(title) {
    f.addMultipleChoiceItem().setTitle(title).setChoiceValues(AGREE).setRequired(true);
  }
  function choice(title, values, help, required) {
    var it = f.addMultipleChoiceItem().setTitle(title).setChoiceValues(values)
      .setRequired(required !== false);
    if (help) { it.setHelpText(help); }
  }
  function text(title, help, required) {
    var it = f.addTextItem().setTitle(title).setRequired(required !== false);
    if (help) { it.setHelpText(help); }
  }
  function observations(title) {
    f.addParagraphTextItem().setTitle(title || OBS).setRequired(false);
  }
  // Una casella libera per task: costa poco a chi non ha niente da dire, e chi ha visto
  // qualcosa di strano lo scrive dov'e' successo invece che a fine sessione.
  function note(label) {
    f.addParagraphTextItem().setTitle(label + ' - Anything to report about this task?')
      .setHelpText('Optional. Anything odd, surprising or broken, in your own words.')
      .setRequired(false);
  }
  // Le schermate dell'applicazione, con i riquadri rossi sulle parti che il task nomina.
  var shots = null;
  function image(name, caption) {
    if (!SHOT_FOLDER) { return; }
    if (shots === null) {
      var folders = DriveApp.getFoldersByName(SHOT_FOLDER);
      if (!folders.hasNext()) { throw new Error('cartella non trovata su Drive: ' + SHOT_FOLDER); }
      shots = folders.next();
    }
    var files = shots.getFilesByName(name);
    if (!files.hasNext()) { throw new Error('immagine non trovata: ' + name); }
    f.addImageItem().setTitle(caption).setImage(files.next().getBlob()).setWidth(740);
  }

  // --- Demografia. L'esperienza con i modelli generativi di immagini non e' curiosita':
  //     chi li usa ogni giorno ha aspettative diverse su che cosa sia un errore.
  f.addPageBreakItem().setTitle('About you');
  choice('What is your current position?',
    ['Bachelor Student', 'Master Student', 'PhD Student', 'Post-doc', 'Assistant Professor',
      'Associate Professor', 'Full Professor', 'Industry', 'Other']);
  choice('How old are you?', ['18-24', '25-34', '35-44', '45-54', '55+']);
  choice('Gender', ['Male', 'Female', 'Other', 'Prefer not to say'], null, false);
  scale5('Your expertise in data visualization', 'Very low', 'Very high');
  scale5('Your experience in designing mockups or interfaces', 'Very low', 'Very high');
  scale5('Your experience with generative image models (for example image editing by prompt)',
    'Very low', 'Very high');

  // --- Codice e ordine. Il codice e' l'unica chiave fra form e log della piattaforma.
  f.addPageBreakItem().setTitle('Before you start')
    .setHelpText(
      'Type the participant code we sent you in the field "participant" of the tool, in both '
      + 'sessions. It is the only thing that connects your answers to the interaction log, and '
      + 'it is not personal data.\n\n'
      + 'Plug your laptop into power and use a desktop or laptop browser: the canvas needs a '
      + 'pointer, not a touch screen.'
    );
  text('Participant code', 'The short code from our email, for example P03.');
  choice('Did you type the code in the tool, in both sessions?', YESNO3);

  // =========================================================================== Sessione 1
  f.addPageBreakItem().setTitle('Session 1 - Overview')
    .setHelpText(
      'Open the Session 1 link. You see:\n'
      + '- left: the Elements of the mockup, the parts the tool recognized, each with a stable '
      + 'id. Clicking one makes it the target of your request.\n'
      + '- center: the mockup, the box where you type the request, and the history of what you '
      + 'asked. You can select an area of the canvas to restrict the edit to it.\n'
      + '- right: the variants the model returns, with the problems the tool detected, and the '
      + 'buttons to accept one.\n\n'
      + 'Look around for a minute before the first task. Nothing to report here.'
    );
  image('zones.png', 'The three zones, as you see them when the session opens.');

  sessionTasks('Session 1', true);

  // =========================================================================== Sessione 2
  f.addPageBreakItem().setTitle('Session 2')
    .setHelpText('Open the Session 2 link. Same two tasks, a different mockup. If anything in '
      + 'the interface looks different from Session 1, that is expected.');

  sessionTasks('Session 2', false);

  // =========================================================================== Toolbar
  // I tre pezzi di CAF stanno solo nella sessione che mostra la toolbar. Non diciamo quale
  // sia: la persona la riconosce perche' i controlli ci sono. Control e Fix si attaccano ai
  // due task che ha appena fatto, cosi' non servono artefatti nuovi.
  f.addPageBreakItem().setTitle('The toolbar')
    .setHelpText(
      'One of the two sessions shows a toolbar with three groups of controls (Control, Avoid, '
      + 'Fix) and the exact prompt that is sent to the model. Go back to that session for the '
      + 'three short steps below, on the mockup you already worked on. If neither session '
      + 'showed such a toolbar, answer "I did not see it" and skip to the end.'
    );
  choice('Which session showed the toolbar?',
    ['Session 1', 'Session 2', 'I did not see it']);

  // Task 3: Avoid. La frase e' dettata, cosi' l'avviso e' lo stesso per tutti. Una
  // generazione sola, ed e' l'unico posto in cui Avoid si misura (sul corpus non e' ablabile).
  // Due pagine, non una: gli avvisi spariscono appena la richiesta cambia, e il primo
  // partecipante ha dovuto contarli a memoria. Si contano mentre sono a schermo.
  f.addPageBreakItem().setTitle('Task 3 - What the tool says about your wording')
    .setHelpText(
      'In the session with the toolbar:\n'
      + '1) Type this request exactly, WITHOUT sending it:\n'
      + '   make it pop a bit and highlight the important part\n'
      + '2) Leave it in the box and answer the questions below while the warnings are still '
      + 'on screen. Do not rewrite anything yet.'
    );
  image('avoid.png', 'The warnings appear under the request box while you type.');
  text('How many warnings appeared on the first wording?',
    'A number, for example 2. Count them on screen now.');
  text('Which codes did the warnings carry?',
    'Copy them as shown, for example AVA-001, CBE-002. Write none if there were no codes.');
  agree('The warnings pointed at a real problem in my wording.');

  f.addPageBreakItem().setTitle('Task 3 - After rewriting')
    .setHelpText('3) Now rewrite the request in your own words, following what the tool '
      + 'suggests, and send it once.');
  choice('After rewriting, was the result closer to what you wanted?', YESNO3);
  note('Task 3');

  // Task 1b: Control. Si riusa la richiesta del Task 1, una regola spenta, un invio.
  f.addPageBreakItem().setTitle('Task 1b - The constraints on the request')
    .setHelpText(
      'Still in the session with the toolbar, on the same mockup:\n'
      + '1) Type again the color request you sent in Task 1 and look at the prompt the tool '
      + 'shows before sending: it is your request plus a list of constraints, each tagged with '
      + 'a code.\n'
      + '2) Switch off the constraint tagged SPC-003 and look at the prompt again.\n'
      + '3) Send the request once with SPC-003 off.'
    );
  image('control.png', 'The rules on the left, and the prompt they build under the request.');
  text('What did the prompt lose when you switched SPC-003 off?',
    'One line, in your own words.');
  choice('With that constraint off, did the result change?',
    ['Yes, parts I had not asked about changed too', 'Yes, in another way', 'No',
      'I could not tell']);
  note('Task 1b');

  // Task 2b: Fix. Si riusa la variante del Task 2, che e' l'operazione che invita il difetto.
  // Quale famiglia esca non si puo' ordinare: il task non la promette.
  f.addPageBreakItem().setTitle('Task 2b - Repairing a defect')
    .setHelpText(
      'Still in the session with the toolbar, on the variants you got in Task 2:\n'
      + '1) Look at the problems the tool reports on a variant.\n'
      + '2) Apply one correction, and only one, then look at the result.\n'
      + 'If the tool reports no problem at all, say so in the first question and skip the rest '
      + 'of this page.'
    );
  image('fix.png', 'The problems found in a variant, each with the correction offered.');
  text('Which problem did the tool report?',
    'Copy the name or the code as shown, for example LGND. Write none if there was no problem.');
  choice('Did one correction repair it?', YESNO3, null, false);
  text('How many corrections did you apply in total?', 'A number.', false);
  observations();

  // =========================================================================== Chiusura
  // Due soli Likert: gli altri due ripetevano le domande dei Task 3 e 2b.
  f.addPageBreakItem().setTitle('The controls')
    .setHelpText('Only about the session that showed the toolbar.');
  agree('The constraints added to my request made the result closer to what I asked.');
  agree('I could tell, from the interface, why a result was wrong.');
  // La previsione del Task 2 si chiude qui, una volta sola, dopo tutte e due le sessioni.
  choice('Now that you have tried, which change do you think the model does worst?', WORST);

  // SUS, dieci item verbatim, 1-5, con "tool" al posto di "system".
  f.addPageBreakItem().setTitle('About the tool')
    .setHelpText('Ten standard statements. Answer about the tool as a whole, both sessions '
      + 'together. 1 = Strongly disagree, 5 = Strongly agree.');
  var SUS = [
    'I think that I would like to use this tool frequently.',
    'I found the tool unnecessarily complex.',
    'I thought the tool was easy to use.',
    'I think that I would need the support of a technical person to be able to use this tool.',
    'I found the various functions in this tool were well integrated.',
    'I thought there was too much inconsistency in this tool.',
    'I would imagine that most people would learn to use this tool very quickly.',
    'I found the tool very cumbersome to use.',
    'I felt very confident using the tool.',
    'I needed to learn a lot of things before I could get going with this tool.'
  ];
  SUS.forEach(function (s) { scale5(s, 'Strongly disagree', 'Strongly agree'); });

  // Esplorazione libera: facoltativa, fuori dalle misure confrontate. Chi ha tempo la fa.
  f.addPageBreakItem().setTitle('Last thing');
  observations('Optional, about five minutes: go back to either session, take the mockup '
    + 'wherever you want, and tell us what you tried to get and where it stopped.');
  observations('If you kept using a tool like this in your work, what would have to change '
    + 'first?');

  Logger.log('ITEMS: ' + f.getItems().length);

  // --- I due task misurati, uguali in ogni sessione, cosi' le due condizioni si confrontano
  //     voce per voce. La previsione sta solo nella prima sessione: e' il baseline di cosa la
  //     persona concludeva senza lo strumento, e dopo la prima sessione non e' piu' cieca.
  function sessionTasks(label, withPrediction) {
    // I titoli portano l'etichetta della sessione: nell'export del form le colonne
    // di Session 1 e Session 2 si distinguono per nome, non per posizione.
    function p(t) { return label + ' - ' + t; }
    f.addPageBreakItem().setTitle(label + ' - Task 1 - A simple change')
      .setHelpText(
        '1) Click one element on the left to target it.\n'
        + '2) Ask to change the color of that element, naming the color you want.\n'
        + '3) Look at the variants and accept one. You may send the request twice at most: if '
        + 'the second one is still not right, accept the closest and say so.'
      );
    image('request.png', 'The four steps of a task, in the order you do them.');
    text(p('How many requests did you send before accepting one?'), 'A number, 1 or 2.');
    choice(p('Did the accepted result match what you asked?'), YESNO3);
    choice(p('Did anything change that you had not asked to change?'),
      ['No', 'Yes, something small', 'Yes, something that mattered', 'I could not tell']);
    note(label + ' - Task 1');

    if (withPrediction) {
      f.addPageBreakItem().setTitle(label + ' - Before Task 2')
        .setHelpText('Answer before you touch the tool again, and do not come back to change '
          + 'it. We ask this once, in this session only.');
      choice(p('Which of these three changes do you expect the model to do worst?'), WORST);
    }

    f.addPageBreakItem().setTitle(label + ' - Task 2 - Removing an element')
      .setHelpText(
        '1) Pick one element on the left, a bar or a slice.\n'
        + '2) Ask to remove exactly that element and nothing else.\n'
        + '3) Look at the variants. Accept one only if the element is gone and the rest is '
        + 'unchanged. You may send the request three times at most: if none of them is right, '
        + 'say so and move on.'
      );
    choice(p('Did the element disappear?'),
      ['Yes, and nothing else changed', 'Yes, but something else changed too',
        'Partly', 'No']);
    text(p('How many requests did you send on this task?'), 'A number, 1 to 3.');
    choice(p('I asked to remove one single element, named explicitly.'), ADHERENCE);
    agree(p('I could tell from the result whether the tool had done what I asked.'));
    observations(p(OBS));
  }
}
