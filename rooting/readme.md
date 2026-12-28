This folder contains the pyton scripts needed to extract splats from device RAM right 
after downloading them as per [this procedure](https://www.reddit.com/r/GaussianSplatting/comments/1tnkj5f/comment/ph77byl/) by user [1137167425](https://www.reddit.com/user/1137167425/),
reported also below (copied 20126/12/28 and amended by me with links. typo fixing and additional data):

-------------

## Short summary

With help from ChatGPT, I exported my own Hyperscape scan by rooting my Quest 3 with [Singularity](https://github.com/Lumince/singularity/releases), using [Frida](https://github.com/frida/frida) to capture the [SPZ](https://github.com/nianticlabs/spz) buffer during scene loading, and decoding it into a standard 3DGS PLY. The captured SPZ uses Hyperscape-specific rotation and color encoding (0x0C), so ordinary decoders may misread it. Decoded parameters matched the headset’s native output within floating-point rounding, but rendering can still differ between viewers.


**Rooting can brick your headset—this is for reference only, and compatibility with other versions is unverified.**

## Tested device and APK

- Headset: Meta Quest 3
- System incremental build: 52433670036000520
- Build ID: UP1A.231005.007.A1
- Android version: 14
- Hyperscape version: 17.0.0.1.262
- Hyperscape versionCode: 1015808524
- Package: com.meta.HyperscapeHmdCapture

These are the values read from my device, not a claim that this works on every 
firmware or Hyperscape version.

## 1. Root 

You must "root" your device using "[Lumince/Singularity](https://github.com/Lumince/singularity/releases)." tool; if you don't even know what "rooting" is, just stop here: an improper rooting procedure can "brick" your headset, i.e. make it unusable **forever**.

If Singularity [README](https://github.com/Lumince/singularity/blob/main/README.md) lists your Quest 3 incremental build as a confirmed build, you can proceed, else **JUST STOP HERE.**

Builds supported by Singularity as of december 2026 (check yours using **adb shell getprop ro.build.version.incremental**):

- Quest 3 (Eureka)  52.433.670.036.000.520 (Fugu)
- Quest 3s (Panther) 3.814.840.024.700.610 (Fugu) (already patched by meta to 4.183.210.022.500.610  in December 2026!)
- Quest 2 (Hollywood) 52.371.960.014.100.150 (Kugel)
- Quest Pro (Seacliff) 51.583.910.014.400.340(Kugel)

Next steps:

- 1a) Enable developer mode/ADB access on device
- 1b) connect the headset to PC via USB cable
- 1c) accept the debugging prompt on the headset

Once your headset is connected to PC, you can check if it is compliant with this hacking procedure by entering these commands from windows console:

- **adb devices**
   -  Lists all the android devices connected to the PC
- **adb shell getprop ro.build.version.incremental**
   -  Tested on: 52433670036000520
- **adb shell getprop ro.build.display.id**
   - Tested on UP1A.231005.007.A1
- **adb shell getprop ro.build.version.release**
   -  Tested on Android version 14
- **adb shell uname -r**
   -  Example: 5.10.252-ge3ce31dc3774
   -  Not specified in original procedure, but specified in compatibility list of alternative rooting method based on https://github.com/mlsplays/ROOTBEER-Lantern

Download the APK from [Singularity Releases](https://github.com/Lumince/singularity/releases), then install it:

 **adb install -g Singularity.apk**

Follow the app’s Wireless ADB setup, then press **Root Now**. 
According to the project instructions, successful rooting causes a soft reboot; 
do not try to root again after that.

Follow the repository’s root instructions and **avoid writing directly to partitions**.

## 2. Prepare Frida

[Frida](https://frida.re/) is a dynamic instrumentation toolkit for developers, reverse-engineers, and security researchers.

Singularity includes a Frida-Server feature. 
Enable it and install the corresponding computer-side packages:

 **python -m pip install frida frida-tools numpy**

Make sure the computer-side Frida version matches the device’s Frida server. 

Check connectivity:

  **frida --version**
  **frida-ps -U**
 
Open Hyperscape before running the capture scripts. The native library must already be loaded.

The scripts below automatically select a USB device. 

### Choosing between multiple devices connected

If multiple devices are connected, replace:

 device = frida.get_usb_device(timeout=10)

with:

 device = frida.get_device("YOUR_ADB_SERIAL", timeout=10)

Replace "YOUR_ADB_SERIAL" with the number returned by:

  **adb devices**
  

## 3. Extract the splats from headset RAM

This step explains how to capture the original model buffer-

Download script [capture_model.py](https://github.com/jumpjack/Hyperscape-extractor/blob/main/rooting/capture_model.py).

It hooks SetModelDataBuffer in libConstellusUnityPlugin.so. 
For the version inspected, the relevant arguments were:

- args[0]: model name/path
- args[1]: model data pointer
- args[2]: data length

The script keeps capturing instead of stopping at the first model. 
This matters because switching scenes can load a refresh scene before loading your actual scan.

Run:

 **python capture_model.py**

Then switch away from your scan and reload it in the headset. Check the saved model names before choosing the file.

Test target was 735382942871737; 1205398514674441 was only the refresh scene.

The target capture contained:

* Compressed size:   9,854,615 bytes
* Decompressed size: 25,040,912 bytes
* SPZ version:       2
* Points:            391,264
* SH degree:         3
* Fractional bits:   12
* Flags:             0x0C

Your splat is now downloaded! But it could be rendered weirdly on some systems/apps/devices; in such case, go to next step

## 4. Convert the Hyperscape SPZ to standard PLY

Download [convert_hyperscape.py](https://github.com/jumpjack/Hyperscape-extractor/blob/main/rooting/convert_hyperscape.py).

This converter deliberately supports only  the layout inspected while preparing this procedure: **SPZ v2, SH degree 3, flags 0x0C**. It rejects other layouts rather than guessing.

It handles the axis-angle rotation encoding and the custom SH color conversion. The constants below preserve the float32 values used in the inspected decoder.

PLY stores log-scales and opacity logits, so those values are not exponentiated or passed through sigmoid before writing.

## 5 - Optional: capture the headset’s native decoded arrays

To verify the converter, it was also hooked:

  **_ZN10hyperscape3spz15unpackGaussiansERKNS0_15PackedGaussiansE**

The following script depends on the ARM64 return convention and native structure layout from the Hyperscape library I inspected. It is version-specific, not a general-purpose API.

Download [capture_decoded.py](https://github.com/jumpjack/Hyperscape-extractor/blob/main/rooting/capture_decoded.py). 

Set TARGET_POINTS to the point count printed by the raw capture script.
Point count is only a filter: if two scans have the same count, load only the intended scan while capturing.


Run:

  **python capture_decoded.py**
  
Reload the target scan after the hook is active. This produces:

- captures/native_decoded_arrays.npz
- captures/native_decoded.ply

THE END


