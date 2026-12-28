This folder contains the pyton scripts needed to extract splats from device RAM right 
after downloading them as per [this procedure](https://www.reddit.com/r/GaussianSplatting/comments/1tnkj5f/comment/ph77byl/) by user [1137167425](https://www.reddit.com/user/1137167425/),
reported also below:

-------------

TL;DR: With help from ChatGPT, I exported my own Hyperscape scan by rooting my Quest 3 with Singularity, using Frida to capture the SPZ buffer during scene loading, and decoding it into a standard 3DGS PLY. The captured SPZ uses Hyperscape-specific rotation and color encoding (0x0C), so ordinary decoders may misread it. Decoded parameters matched the headset’s native output within floating-point rounding, but rendering can still differ between viewers.

Tested on Quest build 52433670036000520, Hyperscape 17.0.0.1.262. **Rooting can brick your headset—this is for reference only, and compatibility with other versions is unverified.**

Tested device and APK

- Headset: Meta Quest 3
- System incremental build: 52433670036000520
- Build ID: UP1A.231005.007.A1
- Android version: 14
- Hyperscape version: 17.0.0.1.262
- Hyperscape versionCode: 1015808524
- Package: com.meta.HyperscapeHmdCapture

These are the values read from my device, not a claim that this works on every 
firmware or Hyperscape version.

## 1. Root with Singularity
I used Lumince/Singularity. Its README lists my Quest 3 incremental build as a confirmed build.

Enable developer mode/ADB access, connect the headset, and accept the debugging prompt. 
Check the build:

 adb devices
 adb shell getprop ro.build.version.incremental
 adb shell getprop ro.build.display.id
 adb shell getprop ro.build.version.release

Download the APK from Singularity Releases, then install it:

 adb install -g Singularity.apk

Follow the app’s Wireless ADB setup, then press Root Now. 
According to the project instructions, successful rooting causes a soft reboot; 
do not try to root again after that.

Follow the repository’s root instructions and avoid writing directly to partitions.

## 2. Prepare Frida
Singularity includes a Frida-Server feature. 
Enable it and install the corresponding computer-side packages:

 python -m pip install frida frida-tools numpy

Make sure the computer-side Frida version matches the device’s Frida server. 
Check connectivity:

 frida --version
 frida-ps -U
 
Open Hyperscape before running the capture scripts. The native library must already be loaded.

The scripts below automatically select a USB device. If multiple devices are connected, replace:

 device = frida.get_usb_device(timeout=10)

with:

 device = frida.get_device("YOUR_ADB_SERIAL", timeout=10)

## 3. Capture the original model buffer

Download script capture_model.py. (TBW)

It hooks SetModelDataBuffer in libConstellusUnityPlugin.so. 
For the version I inspected, the relevant arguments were:

- args[0]: model name/path
- args[1]: model data pointer
- args[2]: data length

The script keeps capturing instead of stopping at the first model. 
This matters because switching scenes can load a refresh scene before loading your actual scan.

Run:

 python capture_model.py

Then switch away from your scan and reload it in the headset. Check the saved model names before choosing the file.

My target was 735382942871737; 1205398514674441 was only the refresh scene.

The target capture contained:

* Compressed size:   9,854,615 bytes
* Decompressed size: 25,040,912 bytes
* SPZ version:       2
* Points:            391,264
* SH degree:         3
* Fractional bits:   12
* Flags:             0x0C


## 4. Convert the Hyperscape SPZ to standard PLY

Download convert_hyperscape.py.

This converter deliberately supports only to the layout I inspected: SPZ v2, SH degree 3, flags 0x0C. It rejects other layouts rather than guessing.

It handles the axis-angle rotation encoding and the custom SH color conversion. The constants below preserve the float32 values used in the inspected decoder.

PLY stores log-scales and opacity logits, so those values are not exponentiated or passed through sigmoid before writing.

##5 . Optional: capture the headset’s native decoded arrays

To verify the converter, I also hooked:

  _ZN10hyperscape3spz15unpackGaussiansERKNS0_15PackedGaussiansE

The following script depends on the ARM64 return convention and native structure layout from the Hyperscape library I inspected. It is version-specific, not a general-purpose API.

Download capture_decoded.py. 

Set TARGET_POINTS to the point count printed by the raw capture script.
Point count is only a filter: if two scans have the same count, load only the intended scan while capturing.


Run:

  python capture_decoded.py
  
Reload the target scan after the hook is active. This produces:

- captures/native_decoded_arrays.npz
- captures/native_decoded.ply

