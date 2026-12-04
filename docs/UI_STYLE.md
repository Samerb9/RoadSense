# UI style guide

How RoadSense screens are built. Read this before changing or adding UI, and follow it so every screen looks like one app. When a rule here conflicts with what a screen does today, fix the screen.

Tokens live in `app/src/theme/index.ts`. Use them. Do not hard code colours, radii or spacing.

## Appearance

- Follows the system light or dark setting. Never force one.
- **One brand colour: light blue** (`accent`, `#5BB8F5`). It fills the main action, selected chips and map markers, and tints the tab bar. Fills use `onAccent` text. On the page, small blue text and icons use `accentText`, which is a contrast-safe shade of the same blue.
- **No other colours.** Red (`danger`) is only for destructive actions and errors. There is no green, amber or purple. Event types (pothole, speed bump, manhole, rough patch) are told apart by their icon and label, never by colour (`CLASS_INFO` in `src/labeling/classes.ts`).
- Status words use text only: the accent for good, red for bad, muted otherwise. No filled pill or chip behind small text, and no tinted box for notices. A notice is an icon and text.
- The logo is a pin over a road. The current icons are the orange pin on navy, built from `scripts/icon-source/make-pin-icons.py` (needs Chrome and Pillow). Do not run the older `scripts/generate-app-icons.py`: it would overwrite them with the previous logo. Do not edit those files by hand. Use `BrandMark` for the in-app mark, for example in empty states.

## Native chrome and Liquid Glass

- The bottom bar is the native tab bar (`NativeTabs`), so iOS 26 draws Liquid Glass. Each tab is its own native stack (`(drives)`, `(map)`), so it has a native header.
- Header buttons and menus are native: `Stack.Toolbar`, `Stack.Toolbar.Button` and `Stack.Toolbar.Menu` with `MenuAction` items (`isOn` for checkmarks, `unstable_keepPresented` for toggles). Do not draw custom header buttons, back buttons or menus. Back buttons show no title.
- Primary page titles are drawn in the screen with `Text variant="title"`.
- Controls floating over the map that are not header items use `GlassSurface` or `GlassIconButton` (`src/components/Glass.tsx`). They fall back to the `mapControl` fill with a hairline border when glass is unavailable or Reduce Transparency is on.
- Keep the map mounted when switching to the list, and put the list over it, so the camera never resets. The swap has no animation.

## Surfaces and shape

- Page background is `colors.page`. Set it on tab root screens explicitly, because the native container is not themed.
- **No outlines.** Cards, buttons, fields and chips are soft filled shapes, never an empty box with a border. `Card` is the `surface` fill with the large radius. A secondary `Button` is a tonal button (the `surface` fill), not an outline. Fields and unselected chips use the page colour on a card, or the surface colour on a plain sheet (`TextField fill`). The only borders left are the rings around map markers, which keep them readable on the map.
- Hairline lines appear only as dividers between rows inside a card.
- Shapes are round: `radii.lg` 20 for cards and buttons, 24 for tiles, pills for chips. Touch targets are at least 44, buttons 56.
- Cards never use the brand colour as a fill. Tiles and the main button do.

## Ease of use

- **Nothing needs explaining.** Do not add instruction text, onboarding pages or helper captions to make a screen understandable. Fix the layout instead: one obvious main action per screen, an icon and one word per action, and a clear order.
- The home screen has one big tile (`ActionTile`): Record. Everything else, including Detect, is behind the More menu.
- Setup is one screen. Checks run by themselves and show a tick or a warning, and a single Start button does the rest.
- Choices use pictures where they can. Sensitivity is three tiles with signal bars (Low, Medium, High). The technical options sit under Advanced.
- **Auto** is one row under the Record tile: an icon, one word and a switch. The icon alone shows the state (watching, or a trip in progress with a live dot), and a small pin count shows today's automatic detections. A build without the background module shows a warning icon in place of the switch.
- A status appears only when something needs attention (for example the server is offline), as an icon and a number.

## Type and labels

- All text uses `Text` (`app/src/components/Text.tsx`). Do not use the bare React Native `Text`.
- **Primary pages** (Drives, Map): a title-size heading.
- **Detail screens** (Drive detail, Sensor check): a small uppercase `SectionLabel` above each card.
- **Form field labels:** sentence case above the field, via `TextField`.
- Do not invent a fourth label style.

## Rows and controls

- Minimum row height 56 (`SettingsRow`). Minimum touch target 44. Buttons are 52 high (`Button`).
- A row that opens something has a chevron. A row that shows a value shows it on the right.
- Selected state of a chip or segmented control is the `accent` fill with `onAccent` text.
- A second line must add something its title cannot. No filler copy. Empty states are a short title ("No drives yet") with an action only when there is one.

## Behaviour and feedback

- **Confirmations:** `useConfirmationSheet`, never a system alert. The safe choice is named after what it keeps ("Keep drive"). The destructive choice is a plain verb ("Delete").
- **Errors:** inline `danger` text near the control, with the curly apostrophe: "Couldn’t export this drive." A permission problem also offers "Open Settings".
- **Haptics:** a selection tick on chip and segment changes, an impact on the main action of a flow and on label taps, a notification haptic when a step finishes. Nothing on plain navigation.
- **Recording screen:** it is for the passenger. Label buttons are as large as the screen allows, the last label is stated in text, and stopping needs a hold so a stray tap never ends a drive.
- **Keyboards:** single line fields show a "done" key. Name fields capitalise each word.
- **Loading:** lists show placeholder cards, not a bare spinner.

## Writing

- No em dashes anywhere, in UI copy, comments or docs. Use a comma, colon, or restructure the sentence.
- Real ellipsis character (…) in loading text. Plain verbs on buttons.

## Motion

- All motion values live in `app/src/motion/index.ts` (`motion.fast`, `base`, `exit`, `spring`). Arriving takes about 240 ms, leaving about 180 ms. Springs settle with no bounce.
- Animate with `Animated` on the native driver (`transform` and `opacity` only), so motion stays smooth while the JS thread is busy recording at 50 Hz. Never drive a width or a layout value from state at sensor rate. The calibration bar is one timed native animation, not a state update per sample.
- Every pressable control eases down while held and springs back (`PressableScale`, which `Button` uses). Use it for label buttons, rows and chips.
- Sheets slide up while the backdrop fades, and slide away before they unmount (`useConfirmationSheet`). Cards that appear on a map ease in (`FadeIn`). A control that comes and goes fades (`Fade`).
- The map and the list swap instantly, with no animation. The map stays mounted under the list, so the camera never resets.
- Moving between screens uses one native transition. Replace a screen instead of popping and pushing. A finished flow ends with a single pop to the root (the summary's Done button).
- Set header options from the first render, never after data loads, so the header never flickers.
- Respect Reduce Motion (`useReducedMotion`): animations become instant.
- Animate layout, not transform or opacity, on anything drawn as Liquid Glass, because glass stops drawing under an animated ancestor.

## Map markers

- Map points are pins (`ClassPin`): a round badge with the event icon and a pointer underneath. Never a plain round dot, because the system location dot is round and a point recorded where you stand would look like extra borders around it.
- Marker views are drawn once and then frozen (`tracksViewChanges`), so after a hot reload they can look empty. Relaunch the app to check markers.

## Charts

- Charts are drawn with `react-native-svg` from a min and max envelope (`decimate`), so a long drive draws as a few hundred strokes and no spike is lost. Neutral line, the accent for label markers, the text colour for the selected marker. No class colours.
- A chart does not animate while you tap or scrub it.
- Edits save as you make them, and the original data is kept (for example `labels_raw.csv`).

## Before you finish UI work

1. Reuse the components in `app/src/components`. If one almost fits, extend it.
2. Check the screen on a device in light and dark mode, with an empty state and a long text case.
3. Run `npx tsc --noEmit` and `npx expo lint` from `app/`, and only the jest files you touched.
4. Update this guide when you change a rule.
