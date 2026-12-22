# Onboarding

Screens of Kettle Video, the first app built on Enamel, from its first launch, where a person chooses the folders that hold their movies and TV shows. All titles, names and paths are examples.

## Onboarding update / Step 2 / Folder list

![The second onboarding step: a question at the top, then the folders it suggests, grouped under the headers INTERNAL STORAGE and SD CARD, and the hint bar at the bottom](step-2-folder-list.png)

The part this design adds to Enamel is the **two section headers**, "INTERNAL STORAGE" and "SD CARD" (#91). The rest of the screen shows where they sit.

### Components

- **Step label:** "Step 2 of 3".
- **Section header**, twice, each with an icon and a detail. They are drawn from Group band's outlined kind with its outline left out, because the component doesn't exist yet.
- **List / Row**, five times: the first, "Internal storage › Videos › TV Shows", is Focused; the others are Default. One has a **Badge**, "USED FOR MOVIES".
- **Button / Default**, "Use this folder", on the focused row, Focused.
- **Hint bar**, with three hints.

### Layout

- From top to bottom: a darker top section with the step label, the question and the intro; then the list, in a centred column: the Internal storage header and its two rows, the SD card header and its row, then two rows of other choices; the hint bar, pinned to the bottom. The list scrolls above the hint bar.
- **A section header** is as wide as the rows under it. The icon starts at the rows' left edge, `--en-space-icon` before the name. The detail is at the right end, ending where a row's text ends (`--en-space-inset` from the row's edge).
- **Under a header,** its first row follows after about `--en-space-gap`. Above a header there is more space, so each header stays with its own rows.
- **Focus** is on the "Use this folder" button of the first row.

### Section header

| | Text | Look |
|---|---|---|
| Name | "Internal storage", "SD card" | Capitals, semibold (600), letter-spaced (`--en-caps-tracking`), `--en-text-body`, `--en-text-strong` |
| Icon | none | 24px, in the name's colour: the drive for "Internal storage", the card for "SD card" |
| Detail | "2 suggested folders", "1 suggested folder" | `--en-text-small`, regular weight, `--en-text-muted`, as typed |

No fill, outline, background or shadow.

### Every text

- Step label: "Step 2 of 3"
- Question: "Which folder has your TV Shows ?", with "TV Shows" in the accent colour
- Intro: "It can be in a different place from your movies. Inside it, each show should have its own folder."
- Headers: "Internal storage", "2 suggested folders"; "SD card", "1 suggested folder"
- Rows:
  - "Internal storage › Videos › TV Shows", "1 video in 1 folder · Caminandes", with the button "Use this folder"
  - "Internal storage › Videos › Movies", with the badge "USED FOR Movies", "7 videos in 5 folders · Big Buck Bunny, Sintel"
  - "SD card › Open movies", "2 videos in 2 folders · Elephants Dream, Tears of Steel"
  - "Browse somewhere else"
  - "I don't have TV shows", below the visible part of the screen
- Hints: A "This is my tv shows folder", B "Back", Y "Look again" (cut short to "LOOK" on the board)

### States

- **Shown:** both headers with an icon and a detail, on their own line each.
- **Not drawn:** a header without an icon or a detail, and a long name with the detail on its own line.

### Not in the design system

- The section header (#91).
- The darker top section and the centred column (#92).

### Layout parts (#92)

- **Section band:** the top section runs the full width, behind the step label, the question and the intro, in `#0B0F12`, darker than the page (`--en-surface-page`, `#0E141B`). It has no edge or shadow. Its content starts at the column's left edge, with about `--en-space-inset` above and below it.
- **Content column:** everything but the hint bar sits in one centred column, about two thirds of the screen wide. The band's content, the headers and the rows share its left and right edges. The hint bar runs the full width.
