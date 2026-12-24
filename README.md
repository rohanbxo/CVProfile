# CVProfile

The personal site of Rohan Burugapalli, AI/ML Engineer: a small, made-up computer desktop called **Daybreak**, in the glossy Frutiger Aero style of about 2004–2012. Live at https://rohanbxo.github.io/CVProfile/, and inside the computer in https://beerohan.com.

Plain HTML, CSS and JavaScript. No frameworks, no build step.

## How it works
- The CV text is in `index.html`, once. Each `<section class="app">` is a window on the desktop and a chapter of the plain Quick CV page (`#quick`). Without JavaScript the page shows as that plain page.
- `data-material` (`felt`, `leather`, `steel` or `glass`) is what the window's paper lies on.
- `data-title`, `data-icon`, `data-w` and `data-h` on a section set its window's title, icon and first size.
- Some windows hold an object instead of paper (badge, page, envelope, certificate). Their styles are together in part 8 of `style.css`.
- `assets/cv-page.webp` is a picture of the PDF. When the PDF changes, make it again: `pdftoppm -r 110 -png BurugapalliRohan.pdf page`, then save it 440 pixels wide as WebP.
- Any button or link with `data-open="<section id>"` opens that window. `…/CVProfile/#experience` opens straight to one.
- Phones get a home screen and full-screen windows.
- The start-up screen takes about a second, and any key or tap skips it.

## Files
- `index.html`: the CV and the desktop's bars
- `style.css`: the look; numbered parts are listed at the top
- `main.js`: windows, dock, icons, menu, start-up screen, Escape
- `pip.js`: Pip, the glass orb who lives on the desktop. Pip stays below the windows and rests only on free spots; visitors can hide Pip from the main menu. The lines Pip says are at the top.
- `assets/`: icons, Pip's layers, textures, wallpaper, font (Open Sans, SIL Open Font License) and favicon
- `design/`: the sources of the pictures: `icons.py` (3D models, rendered with Blender), `characters.py` (Pip; `--parts` renders the layers), `clouds.py`, `textures.html` and `wallpaper.html`. The site doesn't load these.
- `BurugapalliRohan.pdf`: the full CV

## Must not break
- The address and the name `BurugapalliRohan.pdf`: the room links to both.
- The "Framed inside Rohan's Room" block in `main.js`: Escape closes the start-up screen, menu, window or Quick CV page first, and only then goes to the room.

## Run locally
```sh
python3 -m http.server
```
Then open http://localhost:8000.
