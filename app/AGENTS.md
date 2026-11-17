This is an Expo/React Native mobile application. Prioritize mobile-first patterns, performance, and cross-platform compatibility.

## Expo has changed, do not trust your training data

Expo ships breaking changes every SDK release. APIs you remember are likely renamed, moved, or removed. Before writing any code that touches an Expo, EAS, or React Native API:

1. Read the major version of the `expo` package in `package.json`.
2. Fetch the matching versioned docs: `https://docs.expo.dev/versions/v<major>.0.0/`
3. For anything else, fetch https://docs.expo.dev/llms.txt: an index of all Expo docs with corrections to common LLM misconceptions. Follow its links to the specific page you need; never answer from memory.

## Commands

Use `bunx` instead of `npx` if the project uses bun (`bun.lock` present).

```bash
npx expo install <package>  # ALWAYS use instead of npm/yarn/pnpm/bun add: resolves SDK-compatible versions
npx expo start              # start the dev server
npx expo lint               # lint
npx tsc --noEmit            # typecheck
npx expo-doctor             # diagnose dependency and config issues
npx expo install --fix      # fix incompatible package versions
```

Run lint and typecheck before declaring any task done.

## Navigation & Routing

- Use **Expo Router** for all navigation. Routes live in `src/app/`: every file there is a screen, `_layout.tsx` files define navigators. Keep non-route code (components, hooks, utils) outside `src/app/`.
- Import `Link`, `router`, and `useLocalSearchParams` from `expo-router`.
- Docs: https://docs.expo.dev/router/introduction.md

## Building with EAS

Use EAS to build, sign, and submit the app in the cloud (`eas build`, `eas submit`) and to ship over-the-air updates (`eas update`): no local Xcode or Android Studio required. Run EAS CLI as `bunx eas-cli <command>` in Bun projects, or `npx eas-cli@latest <command>` otherwise; substitute that for bare `eas` in docs examples.
Docs: https://docs.expo.dev/eas/index.md

## Rules

- If `ios/` and `android/` directories do not exist, they are generated (Continuous Native Generation). Never create or edit them by hand: configure native behavior in `app.json` and config plugins.
- Expo Go only includes its bundled native modules. After adding a library with native code, the app needs a development build: `npx expo run:ios|android` locally, or `eas build --profile development`.
- Prefer recommended Expo modules over third-party libraries, and check your available skills before adding dependencies. Docs: https://docs.expo.dev/versions/latest/index.md

## RoadSense project rules

- Read `../docs/FEATURES.md` at the start of every session, and before suggesting or building a feature. Update it in the same change when a feature is added, removed or changed.
- Read `../docs/UI_STYLE.md` before changing UI, and follow it. Use the tokens in `src/theme/index.ts` and the components in `src/components`.
- `../docs/CHANGELOG.md` logs store builds, decisions and known issues, newest first. Add an entry whenever a build is submitted or a decision is worth remembering.
- Do not use em dashes in UI copy, comments, docs or replies. Use a comma, a colon, or restructure the sentence.
- The bottom bar is the native tab bar (`expo-router/native-tabs`). Do not replace it with a custom one.
- Builds: `production` goes to TestFlight, `device` is an ad-hoc build for USB install, `dev` is the dev client (`APP_VARIANT=development`, bundle ID `com.chris.roadsense.dev`). Run `eas build` from `app/` with `EAS_NO_VCS=1` until the repo has a clean history.
- Run only the jest files you touched. Do not run the full suite while an emulator is up.
- The window and feature definitions are a contract with the Python side: `docs/FEATURE_SPEC.md`, `spec/features_ref.py` and `spec/test_vectors.json`. Change them together, bump `SPEC_VERSION`, regenerate the vectors (`python3 spec/features_ref.py`) and keep `src/__tests__/features.test.ts` passing.
- The app and the server agree on `docs/API_CONTRACT.md`. Only detection fields ever leave the phone, and only when "Send detections" is on.
- `src/auto/` is Auto mode. `controller.ts` (when to start and stop) and `clips.ts` (clips around detections) are pure and tested. `service.ts` and `task.ts` use the native task manager, which older builds lack, so it is loaded defensively through `native.ts`. `task.ts` must stay the first import of the root layout. Mock detections are never saved, and Auto never uses the Mock.
