# New method

Reported working on latest and last version of Hyperscape, 17.0.0.262 , not tested by me:

https://www.reddit.com/r/GaussianSplatting/comments/1tnkj5f/comment/ph77byl/

Method requires rooting Quest3, so **be careful** because you could brick it forever!


# Old method


*** BROKEN! ***
===============

Since v. 16.x.x.x, splats are totally hidden inside internal Quest memory (probably in /android/data/data/com.meta.HyperscapeHmdCapture of internal storage) and not accessible in any way, and links to the  server which hosts them are even deleted by the app in its internal logs!

**Update:** a method that works on rooted Quests has been reported. See [Successful alternative: root + Frida](#successful-alternative-root--frida-october-16-2026) at the bottom.

-------------------

# Hyperscape-extractor
Can gaussian splats  be extracted from Meta Quest Hyperscape? Officially not... but maybe yes.

In case you succeed in extracting a "suspicious" file from Meta Quest (in com.meta.HyperscapeHmdCapture folder  or something like that) , try submitting it to [this page](https://jumpjack.github.io/Hyperscape-extractor/splat-extractor-google.html) or[ this new page](https://jumpjack.github.io/Hyperscape-extractor/splat-extractor-new.html) for analysis and SPZ extraction.

You can also try this procedure (no tested) to extract files from Quest using a PC:

- Enable developer mode on Quest;
- Connect your Quest 3 to PC via USB (note: with Sidequest it is also possible WiFi connection for ADB debugging);
- Launch Hyperscape Capture;
- Open one of your splats;
- From your PC, run "adb bugreport" connected via USB (you can use commandline from DOS windows, or SideQuest graphical interface); 
- A report  will be generated; inside the report you will find a txt file with the name of the bugreport;
- Inside the txt file, search for your world name in a line like _"HorizonWorldsApp: Event: Successfully fetched world metadata for world id: **33905429**....."_ ;
- Search the id with an underscore upfront and you should find a line  like _"HorizonWorldsApp: Asset: Registering asset loader 'CdnContainer_World_33905429...' (priority=0, assetContext=339054369..., hasNonDefaultAssetLoader=true)"_; in the next line there is the link to **download your splat** (valid only for you and only for this session), like _"HorizonWorldsApp: Worlds: Starting load of blob stream from https://scontent-ham3-1.xx.fbcdn.net/m1/v/t0.88647-6/An8vuxsKcVa203bnk6v-9-48h-mGsXD..... and range of size 320"_;
- Open the downloaded raw splat in [this page](https://jumpjack.github.io/Hyperscape-extractor/splat-extractor-google.html) to extract the .spz file in it;
- Load the .spz file in a desktop splat viewer like [https://scaniverse.8thwall.app/model-viewer/](https://scaniverse.8thwall.app/model-viewer/) by Scaniverse, or in [this one](https://wakufactory.jp/wxr/splats/splatview.html) which also runs on Quest itself.


Example output:
<img width="1329" height="857" alt="image" src="https://github.com/user-attachments/assets/d77b0f10-296b-4fba-a36c-d1894078afeb" />

Start offset of the chunk 14 containing the SPZ file should be always available (to be confirmed) at offset 0x010c of raw file downloaded from Quest device:

- 0x0100 00 03 3A 8E 76 E9 5A E6 00 00 00 00 **00 04 BF 1F**

End offset can be calculated from offset of next chunk stored at 0x012c:

- 0x0120 00 04 85 67 9C BF 7D 2C 00 00 00 00 **00 72 70 29**


Besides the SPZ files there are many other files and data inside the raw file, yet to be decoded.

- Splat editor: [https://superspl.at/editor](https://superspl.at/editor)
- Splat viewer: [https://www.wakufactory.jp/wxr/splats/splatview.html](https://www.wakufactory.jp/wxr/splats/splatview.html)

# Successful alternative: root + Frida (October 16, 2026)

**Yes, it is possible to extract a Hyperscape scan from recent app versions, but only with a rooted headset.** Since the splat is no longer reachable from storage or logs, the only way found so far is to grab it from the app's memory at the moment the headset loads it.

The method was documented by a [Reddit user in r/GaussianSplatting](https://www.reddit.com/r/GaussianSplatting/comments/1tnkj5f/comment/ph77byl/) (summarised with ChatGPT). The full scripts are in that comment; this section only lists what they used and the overall flow.

## Tested environment

| Item | Value |
|---|---|
| Headset | Meta Quest 3 |
| System build (incremental) | `52433670036000520` |
| Android | 14 (`UP1A.231005.007.A1`) |
| App | `com.meta.HyperscapeHmdCapture` 17.0.0.1.262 (versionCode `1015808524`) |

Other builds and app versions are unverified.

## Requirements

- **A rooted Quest** using [Singularity](https://github.com/Lumince/singularity). Your system build must be one of the builds it supports. At the time of writing its README lists:
  - Quest 3 (Eureka): `52433670036000520` (Fugu)
  - Quest 3S (Panther): `3814840024700610` (Fugu)
  - Quest 2 (Hollywood): `52371960014100150` (Kugel)
  - Quest Pro (Seacliff): `51583910014400340` (Kugel)

  The number is the build ID. Read it with `adb shell getprop ro.build.version.incremental`, or find it in the Quest update settings.
- Developer mode and ADB enabled on the headset, with the USB or wireless debugging prompt accepted.
- A PC with Python and ADB, plus `frida`, `frida-tools` and `numpy` (`python -m pip install frida frida-tools numpy`).
- Frida server on the headset. Singularity has a Frida-Server feature. The PC-side Frida version must match the server's.
- Hyperscape installed, with the scan you want to export already in your account.

## Limits

- Everything above is specific to the versions in the table. Symbol names, argument order and the SPZ layout may change in other app releases.
- The converted splat look bit different from this approach compared to the native hyperscape, but still very similar 
- Alpha values of exactly 0 or 1 become infinite opacity logits in the `.ply`. The converter keeps them instead of clamping.

## Result

- Using it's custom code with unity: 
<img src="unity.jpeg" />

- Using hyperscape beta:
<img src="hyperscape.jpeg" />