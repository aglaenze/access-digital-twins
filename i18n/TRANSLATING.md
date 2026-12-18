# Translating the twins (i18n.py)

The sources are in American English. The catalogs `i18n/<lang>/<domain>.json` map each English key to its
translation; `i18n/source/<domain>.json` lists the keys (`tools/i18n_extract.py`). Languages: `fr` (French),
`da` (Danish), `it` (Italian).

Work in pieces: `python tools/i18n_merge.py chunks <lang>` writes `i18n/work/<lang>/<domain>.<n>.in.json` (a JSON
list of keys); the translator writes `<domain>.<n>.out.json` next to it (a JSON object `{key: translation}`, every
key of the piece, the key copied exactly); `python tools/i18n_merge.py merge <lang>` checks and stores them.

## Rules

- **Readers.** Students of a Bachelor (sometimes high school or Master) in physics, chemistry or materials science.
  Clear, natural, short sentences, as a good textbook in that language would write them. Not word for word.
- **Address.** The English "you" is the student. French: *vous*. Danish: *du*. Italian: *tu*.
- **Keep exactly**, never translated or changed:
  - the tokens `⟦0⟧`, `⟦1⟧`, `⟦a⟧`, `⟦b⟧`, `⟦img0⟧`... (numbers, values and pictures filled in later); every token
    of the key appears once in the translation (the order may change where the grammar needs it);
  - formulas between `$...$` or `$$...$$`, and LaTeX; symbols and units (Å, mm, cm⁻¹, µg, MW, Q, λ, T, Σ...);
  - HTML tags and their attributes (`<b>`, `<div class="...">`...), markdown marks (`**`, `*`, `#`, `- `, tables `|`),
    line breaks, backquoted code;
  - proper names: people (Maja Holm...), companies, places, instruments and facilities (ODIN, LoKI, ESS, PSI, NICOS,
    McStas, Timepix3...), sample names that are names (NWA 7034, Cape York);
  - module/question labels like `Q1`, `X2`, `m3`.
- **Not text** (an identifier, a CSS class, a file name, a key of code, a lone unit): give it back unchanged.
- **Terms** (keep them the same everywhere):

| English | French | Danish | Italian |
|---|---|---|---|
| neutron imaging | imagerie neutronique | neutronbilleddannelse | imaging neutronico |
| pinhole | diaphragme (pinhole) → then *diaphragme* | pinhole-blænde → then *blænde* | diaframma (pinhole) → then *diaframma* |
| open beam | faisceau ouvert | åben stråle | fascio aperto |
| dark (frame) | image noire | mørkebillede | immagine al buio (dark) |
| transmission | transmission | transmission | trasmissione |
| attenuation coefficient | coefficient d'atténuation | dæmpningskoefficient | coefficiente di attenuazione |
| Bragg edge | bord de Bragg | Bragg-kant | bordo di Bragg |
| time of flight | temps de vol | flyvetid | tempo di volo |
| wavelength | longueur d'onde | bølgelængde | lunghezza d'onda |
| chopper | chopper (hacheur) → then *chopper* | chopper | chopper |
| frame overlap | recouvrement des trames | rammeoverlap | sovrapposizione dei frame |
| scintillator | scintillateur | scintillator | scintillatore |
| beam stop | arrêt de faisceau (beam stop) | stråleblokering (beam stop) | beam stop |
| strain | déformation | tøjning | deformazione |
| lattice spacing | distance interréticulaire | gitterafstand | distanza interplanare |
| scattering vector | vecteur de diffusion | spredningsvektor | vettore di scattering |
| small-angle scattering (SANS) | diffusion aux petits angles (DNPA/SANS) | småvinkelspredning (SANS) | diffusione a basso angolo (SANS) |
| tomography | tomographie | tomografi | tomografia |
| beamtime | temps de faisceau | stråletid | tempo fascio |
| proposal | proposition (proposal) | ansøgning (proposal) | proposta (proposal) |
| bench (interactive figure) | banc | øvelsesbænk | banco |
| count (measure) | compter / mesurer | tælle / måle | contare / misurare |
| hint | indice | ledetråd | suggerimento |
| Going further | Pour aller plus loin | Gå videre | Per approfondire |
| first guess | première hypothèse | første gæt | prima ipotesi |
| Difficulty ★★☆ | Difficulté ★★☆ | Sværhedsgrad ★★☆ | Difficoltà ★★☆ |

Decimal numbers stay with a point (they are filled in by the code).

## More terms (chosen during the French translation, 2026-12-18)

| English | French | Danish | Italian |
|---|---|---|---|
| shift (of beam time) | créneau | vagt | turno |
| detector bank | panneau (de détecteurs) | detektorpanel | pannello (di rivelatori) |
| straw (tube) | paille, tube à pailles | strå, strårør | straw (tubo a straw) |
| batch | lot | batch | lotto |
| empty beam | faisceau vide | tom stråle | fascio vuoto |
| cycler | cycleur | cykler | ciclatore |
| rig / load frame | montage / bâti de charge | rig / belastningsramme | banco di prova / telaio di carico |
| cave (shielded room) | casemate | hulen (afskærmet rum) | bunker |
| clast | claste | klast | clasto |
| mentor | mentor / mentore | mentor | mentore |
| Trainee | Stagiaire | Praktikant | Tirocinante |
| Method scientist | Scientifique de méthode | Metodeforsker | Scienziato di metodo |
| Free beamtime | Temps de faisceau libre | Fri stråletid | Tempo fascio libero |

Many keys are **fragments** of one sentence cut around a bold word, a value or a tag (the code puts them back
together): translate each so that the joined sentence reads naturally. The French catalog of the same key
(`i18n/fr/<domain>.json`) shows how a fragment was understood: use it to see the context, never as the source.
