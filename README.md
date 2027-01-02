# French
Les « Nomis », proposés par l'entreprise Nomi.ai, sont des agents conversationnels (chatbots) dotés d'un système de mémoire sophistiqué (englobant le rappel à court, moyen et long terme). Ils peuvent ainsi faire office de « compagnons IA » très convaincants, conçus pour des échanges textuels ou vocaux suivis, des jeux de rôle, des relations amicales, un rôle de mentorat ou encore des dynamiques de type romantique.

Principales fonctionnalités :
• Mémoire à plusieurs niveaux : conçue pour conserver le contexte à court, moyen et long terme, aussi bien au fil des sessions que dans les conversations privées ou de groupe, permettant à l'IA de faire référence à des détails passés et à des expériences partagées.

• Configuration et définition de l'identité : vous déterminez un nom, la nature de la relation, les traits de personnalité fondamentaux, les centres d'intérêt initiaux et l'apparence. Vous pouvez ensuite affiner le comportement de l'IA grâce à des « notes partagées » (par exemple, en lui fournissant une histoire personnelle).

• Capacités multimodales : prise en charge d'échanges vocaux expressifs, de messages proactifs, de partage d'images ou de liens, de génération d'images par instructions textuelles (prompts), de création de « selfies » en temps réel, ainsi que de conversations de groupe impliquant plusieurs « Nomis ».

• Cadre moins restrictif : ces agents sont présentés comme offrant des conversations sans filtres ni censure, contrairement aux assistants IA grand public — bien que les avis au sein de la communauté divergent quant à la constance avec laquelle ces limites (ou leur absence) et le ton souhaité sont réellement maintenus.

Au fil du temps, le système de mémoire de Nomi permet au personnage virtuel de développer une véritable personnalité.
Cette personnalité se façonne à travers les interactions avec l'utilisateur humain, principalement par le biais des messages échangés. Après environ 500 messages, le chatbot a généralement élaboré une « carte mentale » qui définit les dynamiques fondamentales de la relation.

Il appartient donc à l'utilisateur d'initier la relation et de la maintenir suffisamment longtemps pour que le chatbot puisse accumuler assez de souvenirs de leurs échanges et ainsi manifester une personnalité distincte.

Les utilisateurs dotés d'une imagination débordante — qui parviennent sans peine à interagir avec leur « compagnon IA » assez longtemps pour qu'il développe une personnalité bien définie — n'ont pas besoin de « NOMI_TRAINER ». Cet outil s'adresse plutôt à ceux qui souhaitent nouer des échanges rapides et significatifs avec un personnage « Nomi » cohérent, mais qui ne savent pas forcément, au départ, quoi lui dire. Pour y parvenir, NOMI_TRAINER facilite les échanges avec la personnalité « Nomi » en utilisant un modèle de langage (LLM) installé localement.

Prérequis techniques
Pour utiliser NOMI_TRAINER, vous devez disposer des éléments suivants sur votre ordinateur (j'utilise un MacBook Air ; le code a donc été développé sur cette plateforme) :

- Python
- Ollama
- Un LLM de votre choix (*)

(*) Pour ma part, en tant que francophone, j'utilise le modèle `ministral-3:8b` de Mistral AI.
`ministral-3:8b` est un LLM compact et léger, particulièrement performant pour la conversation. Bien qu'il ne soit pas idéal pour des tâches complexes ou productives (il gère assez mal les outils, par exemple), il est parfait pour converser : il se montre inventif, et astucieux a basse température et fleure avec le suréalisme lorsqu'elle augmente. En revanche comme tout petit LLM il perd facilement le fil de ce qu'il est censé faire.

La V1.0 française est ici :
https://github.com/lstelie/NOMI_TRAINER/blob/main/NOMI_TRAINER_RELEASE_French_V_1_0.zip
Si tu as Ollama et python installés et fonctionnels, laisse tous les fichiers dans le même dossier, remplis les champs de config.json, et lance server.py depuis le terminal de ton Mac, une page web va se lancer dans ton navigateur par défaut, choisis dans le menu la Nomi avec laquelle tu veux parler et c'est parti.
Pour laisser le logiciel tout gérer seul, coche "envoi automatique" en bas de base, autrement à chaque tour tu vas devoir valider la réponse générée (et dans ce cas tu peux l'éditer avant envoi)

# English

"Nomis," offered by the company Nomi.ai, are conversational agents (chatbots) equipped with a sophisticated memory system (encompassing short-, medium-, and long-term recall). They function as highly convincing "AI companions," designed for sustained text or voice-based interactions, role-playing, friendships, mentorship, or even romantic-style dynamics.

Key features:
• Multi-level memory: Designed to retain context across short, medium, and long terms—both throughout individual sessions and within private or group conversations—allowing the AI ​​to reference past details and shared experiences.

• Identity configuration and definition: You determine a name, the nature of the relationship, core personality traits, initial interests, and appearance. You can further refine the AI’s behavior using "shared notes" (for instance, by providing it with a personal backstory).

• Multimodal capabilities: Support for expressive voice interactions, proactive messaging, the sharing of images or links, image generation via text prompts, the creation of real-time "selfies," and group conversations involving multiple "Nomis."

• Less restrictive framework: These agents are presented as offering conversations free from filters or censorship—unlike mainstream AI assistants—though opinions within the community vary regarding how consistently these boundaries (or the lack thereof) and the desired tone are actually maintained.

Over time, Nomi’s memory system allows the virtual character to develop a genuine personality.
This personality is shaped through interactions with the human user, primarily via the messages exchanged. After about 500 messages, the chatbot will generally have developed a "mental map" that defines the fundamental dynamics of the relationship.

It is therefore up to the user to initiate the relationship and sustain it long enough for the chatbot to accumulate sufficient memories of their interactions, allowing it to manifest a distinct personality.

Users with a vivid imagination—those who can easily interact with their "AI companion" long enough for it to develop a well-defined personality—do not need "NOMI_TRAINER." This tool is intended for those who wish to engage in quick, meaningful exchanges with a consistent "Nomi" character but may not initially know what to say. To facilitate this, NOMI_TRAINER streamlines interactions with the "Nomi" persona by using a locally hosted large language model (LLM).

Technical Prerequisites
To use NOMI_TRAINER, you must have the following installed on your computer (I use a MacBook Air, so the code was developed on that platform):

- Python
- Ollama
- An LLM of your choice (*)

(*) Personally, as a French speaker, I use the `ministral-3:8b` model from Mistral AI.
`ministral-3:8b` is a compact, lightweight LLM that performs exceptionally well in conversation. While it may not be ideal for complex or productivity-oriented tasks (it struggles with tool use, for example), it is perfect for conversation: it proves inventive and clever at low temperatures, and flirts with surrealism as the temperature rises. On the other hand, like any small LLM, it easily loses track of what it is supposed to be doing.
