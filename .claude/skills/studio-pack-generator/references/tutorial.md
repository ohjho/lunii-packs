# Tutorial: setting up a story folder from scratch

Use this when the user has no story folder yet, the folder is empty, or they
ask how to lay one out. It has two parts: explain the layout using their own
stories, then (if they agree) create the folders for them. The rules behind
each point are in [authoring-rules.md](authoring-rules.md).

## Part 1: Explain, with their stories

If you don't have them yet, ask for the pack's name and the story titles
(placeholders are fine). Then explain in this order, keeping it short:

1. **One folder is one pack, and it holds only the cover.** Optionally add a
   cover picture (`0-item.png`) and the pack's title (`metadata.json`).
2. **Inside it goes exactly one menu folder, and everything else goes in
   that.** The generator ignores anything else at the pack's top level. The
   menu folder's name is spoken when the menu opens, e.g. `1-Pick_a_story`
   says "Pick a story".
3. **In the menu folder, each MP3 is a story and each subfolder is a
   submenu.** Submenus can hold stories and more submenus.
4. **Names set order and titles.** `1-`, `2-` set the order and aren't spoken.
   `_` becomes a space, while `-` elsewhere is kept.
5. **Pictures and spoken titles are optional.** A story's picture is
   `<story>.item.png` next to it. A menu's is `0-item.png` inside its folder.
   Missing ones are generated.
6. **Picture tips:** the Lunii shows 16 shades of gray and turns transparency
   black. Simple, high-contrast landscape pictures on a white background work best.

Then draw the tree with **their** names, for example:

```
<Pack_Name>/                         ← the pack: cover only
├── metadata.json                    ← {"title": "<Pack title>"}
├── 0-item.png                       ← cover picture (optional)
└── 1-Pick_a_story/                  ← the one menu; says "Pick a story"
    ├── 1-<First_story>.mp3
    ├── 1-<First_story>.item.png     ← its picture (optional)
    ├── 2-<Second_story>.mp3
    └── 3-<Submenu_name>/            ← a submenu (optional)
        ├── 0-item.png               ← the submenu's picture (optional)
        ├── 1-<Story>.mp3
        └── 2-<Story>.mp3
```

## Part 2: Create the folders (ask first)

Ask with `AskUserQuestion` whether they want you to create the folders, or
whether they'll do it themselves. If they want you to, collect these. Use
`AskUserQuestion` where there are sensible choices, and plain questions for
free text:

- **Where:** the parent folder. Don't assume a path. Ask.
- **Pack folder name**, e.g. `Bedtime_Stories`. Suggest underscores instead of spaces.
- **Menu folder name.** It's spoken, so offer choices like `1-Pick_a_story`,
  `1-Choose_a_story`, or one based on the pack name.
- **Pack title** for `metadata.json`, e.g. "Bedtime Stories".
- **Submenus** (optional), with their names.

Then:

1. If `<parent>/<Pack_Name>` already exists and isn't empty, **stop and ask**.
   Never write into an existing pack.
2. Create the folders:
   ```bash
   mkdir -p "<parent>/<Pack_Name>/<Menu_name>"            # plus any submenus inside it
   ```
3. Write `<parent>/<Pack_Name>/metadata.json` with the Write tool (not `echo`,
   so quotes and apostrophes stay valid JSON):
   ```json
   {
     "title": "<Pack title>"
   }
   ```
4. Show the result with `find "<parent>/<Pack_Name>" | sort`. Tell the user
   exactly which files to drop where, using their names: MP3s into the menu
   folder (or a submenu), `<story>.item.png` next to each MP3, and an optional
   `0-item.png` in the pack folder and in each submenu.
5. Ask them to say when their files are in place. Then continue with SKILL.md
   Step 3 (command line or web GUI), which leads into preflight.
