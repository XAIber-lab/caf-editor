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
 * parla di "Session 1" e "Session 2", e la mappa la tiene l'autore. I tre task sulla toolbar
 * (Avoid, Control, Fix) esistono solo nella sessione che la mostra, quindi stanno in una
 * sezione a se'.
 *
 * Atteso in Log esecuzione: ITEMS: 58
 */
function buildCafStudyForm() {
  var FORM_ID = '';   // vuoto = crea un modulo nuovo
  var APP_URL = 'http://127.0.0.1:5000';   // da sostituire con l'indirizzo del deploy
  var CONTACT = 'il recapito dell autore';  // da sostituire prima di invitare

  var f = FORM_ID ? FormApp.openById(FORM_ID) : FormApp.create('CAF Studio Evaluation');
  if (!FORM_ID) { Logger.log('FORM CREATO: ' + f.getEditUrl()); }

  var old = f.getItems();
  for (var i = old.length - 1; i >= 0; i--) { f.deleteItem(old[i]); }

  f.setTitle('CAF Studio Evaluation');
  f.setDescription(
    'You will run two hands-on sessions with a tool that edits data visualization mockups from a '
    + 'natural language request, answering the questions of each task as you go. About 45 minutes '
    + 'in total.\n\n'
    + 'We sent you two links, Session 1 and Session 2, and a participant code. Use them in that '
    + 'order: the two sessions differ, and the order matters for the analysis.\n\n'
    + 'Tool: ' + APP_URL + '\n\n'
    + 'Some questions ask for something you read on screen, such as how many requests you made or '
    + 'which code a warning carries. Please report it exactly as shown, even if it surprises you: '
    + 'those readings are the data.\n\n'
    + 'Please do not go back to change an earlier answer once you have seen a result.\n\n'
    + 'Questions: ' + CONTACT
  );
  f.setProgressBar(true);
  f.setCollectEmail(false);

  var AGREE = ['Strongly Agree', 'Agree', 'Disagree', 'Strongly Disagree'];
  var YESNO3 = ['Yes', 'Partly', 'No'];
  var ADHERENCE = ['Yes', 'Mostly', 'No'];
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
  function observations() {
    f.addParagraphTextItem().setTitle(OBS).setRequired(false);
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
      + 'Look around for two minutes before the first task. Nothing to report here.'
    );

  sessionTasks('Session 1');

  // =========================================================================== Sessione 2
  f.addPageBreakItem().setTitle('Session 2')
    .setHelpText('Open the Session 2 link. Same two tasks, a different mockup. If anything in '
      + 'the interface looks different from Session 1, that is expected.');

  sessionTasks('Session 2');

  // =========================================================================== Toolbar
  // I tre task esistono solo nella sessione che mostra la toolbar CAF. Non diciamo quale sia:
  // la persona la riconosce perche' i controlli ci sono.
  f.addPageBreakItem().setTitle('The toolbar')
    .setHelpText(
      'One of the two sessions shows a toolbar with three groups of controls (Control, Avoid, '
      + 'Fix) and the exact prompt that is sent to the model. Go back to that session and do the '
      + 'three tasks below there. If neither session showed such a toolbar, answer "I did not '
      + 'see it" in the first question and skip to the end.'
    );
  choice('Which session showed the toolbar?',
    ['Session 1', 'Session 2', 'I did not see it']);

  // Task 3: Avoid. La frase e' dettata, cosi' l'avviso e' lo stesso per tutti.
  f.addPageBreakItem().setTitle('Task 3 - Wording warnings')
    .setHelpText(
      'In the session with the toolbar:\n'
      + '1) Type this request exactly, without sending it yet:\n'
      + '   make it pop a bit and highlight the important part\n'
      + '2) Read what the tool says about your wording.\n'
      + '3) Rewrite the request in your own words, following what it suggests, and send it.'
    );
  text('How many warnings appeared on the first wording?', 'A number, for example 2.');
  text('Which codes did the warnings carry?',
    'Copy them as shown, for example AVA-001, CBE-002. Write none if there were no codes.');
  agree('The warnings pointed at a real problem in my wording.');
  choice('After rewriting, was the result closer to what you wanted?', YESNO3);
  observations();

  // Task 4: Control. Una regola sola, quella che vincola cio' che non si deve toccare.
  f.addPageBreakItem().setTitle('Task 4 - The constraints on the request')
    .setHelpText(
      'Still in the session with the toolbar:\n'
      + '1) Ask for a simple change and look at the prompt the tool shows before sending: it is '
      + 'your request plus a list of constraints, each tagged with a code.\n'
      + '2) Switch off the constraint tagged SPC-003 and look at the prompt again.\n'
      + '3) Send the same request with SPC-003 off.'
    );
  text('What did the prompt lose when you switched SPC-003 off?',
    'One line, in your own words.');
  choice('With that constraint off, did the result change?',
    ['Yes, parts I had not asked about changed too', 'Yes, in another way', 'No',
      'I could not tell']);
  agree('Seeing the exact prompt helped me understand what the model was told to do.');
  observations();

  // Task 5: Fix. Famiglia LGND, frequente e visibile.
  f.addPageBreakItem().setTitle('Task 5 - Repairing a defect')
    .setHelpText(
      'Still in the session with the toolbar:\n'
      + '1) Ask to rename one category of the chart, or to remove it, so that the legend no '
      + 'longer matches what the chart shows.\n'
      + '2) Look at the problems the tool reports on the variant.\n'
      + '3) Apply one correction, and only one, then look at the result.'
    );
  text('Which problem did the tool report?',
    'Copy the name or the code as shown, for example LGND.');
  choice('Did one correction repair it?', YESNO3);
  text('How many corrections did you apply in total?', 'A number.');
  agree('The correction repaired the defect I had noticed.');
  observations();

  // =========================================================================== Chiusura
  f.addPageBreakItem().setTitle('The three groups of controls')
    .setHelpText('Only about the session that showed the toolbar.');
  agree('The constraints added to my request made the result closer to what I asked.');
  agree('The warnings on my wording pointed at a real problem.');
  agree('The correction panel repaired the defect I had noticed.');
  agree('I could tell, from the interface, why a result was wrong.');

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

  f.addPageBreakItem().setTitle('Last thing');
  f.addParagraphTextItem()
    .setTitle('If you kept using a tool like this in your work, what would have to change first?')
    .setRequired(false);
  f.addParagraphTextItem().setTitle('Anything else you want to tell us.').setRequired(false);

  Logger.log('ITEMS: ' + f.getItems().length);

  // --- I due task che si ripetono in ogni sessione. Stessa forma, cosi' le due condizioni
  //     si confrontano voce per voce. Il Task 2 apre con una PREVISIONE, che e' il baseline:
  //     cosa la persona conclude senza lo strumento, contro cosa conclude con.
  function sessionTasks(label) {
    // I titoli portano l'etichetta della sessione: nell'export del form le colonne
    // di Session 1 e Session 2 si distinguono per nome, non per posizione.
    function p(t) { return label + ' - ' + t; }
    f.addPageBreakItem().setTitle(label + ' - Task 1 - A simple change')
      .setHelpText(
        '1) Click one element on the left to target it.\n'
        + '2) Ask to change the color of that element, naming the color you want.\n'
        + '3) Look at the variants, accept one, or ask again until you are satisfied.'
      );
    text(p('How many requests did you send before accepting one?'), 'A number.');
    choice(p('Did the accepted result match what you asked?'), YESNO3);
    choice(p('Did anything change that you had not asked to change?'),
      ['No', 'Yes, something small', 'Yes, something that mattered', 'I could not tell']);
    choice(p('I followed the steps in order: target first, then the request.'), ADHERENCE);
    agree(p('Getting to a result I could accept took an acceptable number of tries.'));
    f.addParagraphTextItem().setTitle(p(OBS)).setRequired(false);

    f.addPageBreakItem().setTitle(label + ' - Before Task 2')
      .setHelpText('Answer before you touch the tool again, and do not come back to change it.');
    choice(p('Which of these three changes do you expect the model to do worst?'),
      ['Adding new elements', 'Changing colors', 'Removing an element',
        'They are all about the same']);

    f.addPageBreakItem().setTitle(label + ' - Task 2 - Removing an element')
      .setHelpText(
        '1) Pick one element on the left, a bar or a slice.\n'
        + '2) Ask to remove exactly that element and nothing else.\n'
        + '3) Look at the variants. Accept one only if the element is gone and the rest is '
        + 'unchanged, otherwise ask again, up to five times.'
      );
    choice(p('Did the element disappear?'),
      ['Yes, and nothing else changed', 'Yes, but something else changed too',
        'Partly', 'No']);
    text(p('How many requests did you send on this task?'), 'A number.');
    choice(p('Now that you have tried, which change do you think the model does worst?'),
      ['Adding new elements', 'Changing colors', 'Removing an element',
        'They are all about the same']);
    choice(p('I asked to remove one single element, named explicitly.'), ADHERENCE);
    agree(p('I could tell from the result whether the tool had done what I asked.'));
    f.addParagraphTextItem().setTitle(p(OBS)).setRequired(false);
  }
}
