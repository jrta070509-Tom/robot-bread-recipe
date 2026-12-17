# Making-of transcript

## Concept
Title: The Recipe He Left Behind

For the make.fun bounty "One Image: A Friendly Robot Trying to Bake Bread",
we wanted more than a cute robot in a kitchen. The added idea was a small
reflection on humans and robots in the future: an elderly-care robot keeps
baking bread from a handwritten recipe card left by its human, with an empty
chair beside the table. The bread is warm, the kitchen is quiet, and the
steam suggests memory rather than machinery.

## Process
1. First draft: a cheerful robot in an apron holding a tray of golden bread.
2. Feedback: add a thoughtful twist about the future relationship between
   humans and robots, with more emotional depth.
3. Second draft prompt: a friendly elderly-care robot baking bread in a small
   home kitchen, learning from a handwritten recipe card left by its late
   human owner, gently holding warm bread, an empty chair beside the table,
   steam forming a faint heart, warm cinematic light, no text.
4. The generated artwork was reviewed and approved by the author for entry.
5. `main.py` embeds the approved WebP artwork as base64 text so the repository
   stays self-contained; running it writes `output/title.txt` and
   `output/robot-bread.webp`.

## Tools
AI image generation for the artwork; Python 3 standard library only for
`main.py` (base64 + pathlib).
