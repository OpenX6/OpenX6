# Install and recover with OpenX6 Desktop 1.2

[中文](installation-assistant.zh.md)

## Install a build from this computer

1. Connect the computer to the camera hotspot. Keep the camera idle, with an SD card inserted and stable power connected. Tap **Allow** on the camera if prompted.
2. Build your package, then choose **Install via Wi-Fi**. Confirm that the displayed serial suffix belongs to your camera.
3. Keep power and the card connected while the tool transfers the package and the camera installs it and restarts. If the camera stops at the charging screen, press Power briefly to start it.
4. Reconnect to the same camera hotspot if needed. Let the tool finish confirming the installation. If confirmation was interrupted, select the same build again to continue.

This route also works when an older OpenX6 card-update service is not working. It requires working root access and the camera's connection approval; a Wi-Fi connection alone cannot install OpenX6 on unsupported stock firmware.

Installing your own build through this route changes the camera to your desktop Holder (your owner identity) after startup is confirmed. It preserves shooting settings and lens calibration. You do not need the previous owner's private key. Keep your own Holder backup private.

## Install a separately selected package

Choose **File → Force deployment / Recovery** and select a plaintext firmware package.

This sends the original package without changing it. It bypasses the old OpenX6 update service, but the selected package can still refuse installation through its own checks. It does not automatically transfer Holder ownership, and a third-party package may remove OpenX6 or root access.

If the connection drops after installation has been handed to the camera, let the camera finish and reconnect to check its state. Do not start another installation while one is running. If it fails, keep the error message and installation log for diagnosis.

## Official firmware

The desktop installation assistant does not accept encrypted official firmware. Installing official firmware through the SD card or mobile app requires **two confirmations on the camera**. Choose **Cancel** to keep OpenX6; confirming both allows the official installation to proceed and removes OpenX6 and root.

For first installation requirements and build instructions, see the [README](../README.md).
