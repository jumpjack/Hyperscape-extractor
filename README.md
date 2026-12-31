# New method

Reported working on latest and last version of Hyperscape, 17.0.0.262 , not tested by me:

https://www.reddit.com/r/GaussianSplatting/comments/1tnkj5f/comment/ph77byl/

Method requires [rooting Quest3](https://github.com/Lumince/singularity), so **be careful** because you could brick it forever!

### Rooting  (NOT TESTED!)

- Enable developer mode/ADB access on the headset
- Connect the headset to PC with USB cable (accept the debugging prompt on the headset)
- Check if your Quest is compatible by using these commands from DOS window; System incremental build must be equal or lower than **52433670036000520**:
  - adb devices
  - adb shell getprop ro.build.version.incremental
  - adb shell getprop ro.build.display.id
  - adb shell getprop ro.build.version.release
- If version is ok, go on to next steps:
- Download [Singularity](https://github.com/Lumince/singularity) on PC
- Install Singularity from PC to headset with:
   - **adb install -g Singularity.apk**
- Follow the app’s Wireless ADB setup
- Press Root Now; According to the project instructions, successful rooting causes a soft reboot; **do not try to root again after that**.
  
After rooting you should be able to access the super-secret folder /android/data/data/com.meta.HyperscapeHmdCapture , which should contain SPZ files of your splats.

### Grabbing splats from RAM

(see original description)

## Warnings reported in the method
- SPZ files have strange format: "Hyperscape-specific rotation and color encoding (0x0C)"
- Tested on Quest3 version:
   - System incremental build: 52433670036000520
   - Build ID: UP1A.231005.007.A1
- Successful rooting causes a soft reboot; do not try to root again after that.
- Avoid writing directly to partitions; just "play" only with Hyperscape folders, not with system folders.
- Make sure the computer-side Frida version matches the device’s Frida server
- Open Hyperscape before running the capture scripts, because its  native library must already be loaded.
- Before rooting, turn on the internet kill switch (along with enable on boot for it) in AIO Tweaks [What does this mean?!?]
- If you get a black screen after root, and you had magisk modules installed before using Fugu, run this command on PC with root shell. This is nothing to worry about. Its just a magisk hiccup:

  adb shell su -c "magisk --remove-modules"


# Old method


*** BROKEN! ***
===============

Since v. 16.x.x.x, splats are totally hidden inside internal Quest memory (probably in /android/data/data/com.meta.HyperscapeHmdCapture of internal storage) and not accessible in any way, and links to the  server which hosts them are even deleted by the app in its internal logs!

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

----------------

- Splat editor: [https://superspl.at/editor](https://superspl.at/editor)
- Splat viewer: [https://www.wakufactory.jp/wxr/splats/splatview.html](https://www.wakufactory.jp/wxr/splats/splatview.html)

----------------

# Historical timeline

- **May 25, 2026 — Initial investigation:** The original Reddit post discusses the Hyperscape app folder (`Android/data/com.meta.HyperscapeHmdCapture`) and attempts to locate downloaded or cached splats.  
  [Original Reddit thread](https://www.reddit.com/r/GaussianSplatting/comments/1tnkj5f/extracting_meta_hyperscape_gaussian_splats_from/)

- **June 2, 2026 — Container format identified:** Users investigated the downloaded file and identified an SPZ chunk inside the container. One report identified the SPZ chunk's start offset at `0x010c` and the next chunk offset at `0x012c`.  
  [Stack Overflow discussion](https://stackoverflow.com/questions/79874128/how-to-open-convert-a-gaussian-splatting-file-of-unknown-type)

- **June 3, 2026 — SPZ extraction demonstrated:** A sample file and extraction tool became available, demonstrating how to extract SPZ data from the container.  
  [Sample file](https://github.com/jumpjack/Hyperscape-extractor/tree/main/splats/001) · [Online extractor](https://jumpjack.github.io/Hyperscape-extractor/splat-extractor-google.html)

- **October 16, 2026 — Frida memory capture:** A new approach was documented using root access and Frida, capturing model data directly from the Hyperscape process memory.  
  [Reddit comment — Frida method](https://www.reddit.com/r/GaussianSplatting/comments/1tnkj5f/comment/ph77byl/)

# Open question: 
Is the SPZ file only accessible in the Hyperscape process memory, or is it also stored somewhere on the Quest's filesystem, possibly under `/android/data/com.meta.HyperscapeHmdCapture`? This is still an [open question raised by jumpjack](https://github.com/jumpjack/Hyperscape-extractor/pull/2#issuecomment-8098277159).
