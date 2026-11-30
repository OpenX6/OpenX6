# Desktop 1.2: camera export and direct Wi-Fi installation

Mac and Windows use the same camera-side export, staging, handoff and Holder-transfer code. Firmware display: `1.2.36 OpenX6 1.2`.

## Build using an OpenX6 camera

Connect the computer to the camera hotspot, choose **Unpack on my X6**, and select the supported official source firmware. The exporter accepts stock 0.8.825/0.8.827 and an installed OpenX6 system with the supported native-updater ABI. It reads the actual updater fingerprint; a similar display label alone is insufficient. Extraction is isolated, and exported stock modules must match the expected hashes before building. This operation does not install firmware.

## Install the build from this computer

Choose **Install via Wi-Fi** after building. On an installed OpenX6 camera, this release sends its own fresh installation helper. It does not request a scan from, or execute, the installed SD coordinator. Old coordinator defects therefore do not control this handoff.

The helper requires root and checks the selected bytes, camera identity/boot, idle state and copy space. It does not gate a newly built package on the old version, updater fingerprint, Holder or coordinator journal. It uses the native updater from the selected current OpenX6 package; third-party plaintext packages without that component use the installed updater. It never kills a live busy updater. Native firmware integrity/model checks and recovery remain responsible for flashing.

The new on-camera path uses an ordinary installation directory, on internal storage when sufficient or on SD otherwise, temporarily presented at the native package path. There is no loop-image staging, whole-card reader exclusion, or persistent coordinator phase to authorize another installation. A small receipt only records copies to clean up. The package-internal hook preserves settings/keys and replaces programs without an old-version or program-hash allowlist.

Once the camera has switched from the recorded source slot to the target slot, rebooted, completed initialization and marked that new boot successful, the desktop replaces the five public Holder roles with those from this computer's verified build. The new public keys must exactly match the running target image and the local Holder profile. Previous public roles are retained in an on-camera transaction backup; settings, calibration and the camera's SSH host identity are retained. No previous Holder private key is used or requested. The user's private keys remain on their computer.

If Wi-Fi disconnects, reconnect and choose the same build again. A pending installation resumes boot/Holder confirmation instead of sending or flashing the package again. A new explicitly selected build archives an unrelated or malformed local pending receipt and starts a fresh attempt, subject to the actual updater being idle. Resuming the same build still validates its Holder identity. A successful transfer is not reported as a confirmed successful boot. A reboot back into the source slot, including a same-version recovery failure, is not accepted as installation success and cannot authorize a Holder change.

## Force deployment / Recovery

**File → Force deployment / Recovery** accepts a selected plaintext MWFI package without requiring an OpenX6 release identifier, Holder signature, filename convention or target display version. It uses the same fresh helper. Transfer integrity, platform compatibility and active-upgrade checks remain. Installing a separately selected third-party package does not automatically change its Holder or assume that it preserves root.

This mode transfers the selected package byte for byte. It does not rewrite the installer, bypass its checks, archive target-specific installer records, or repair a rejection from recovery. Internal/SD staging uses available space, with the existing reserve, rather than interpreting target installation checks. A package's own failure remains its own failure; “force” refers only to bypassing the installed coordinator. In particular, this is not a promise that an old 1.1 installer accepts a current system. There is no automatic retry after an uncertain handoff.

## Access boundary

These operations require an available, authorized root transport. The desktop currently uses the existing camera Wi-Fi command entry with the camera's normal connection approval. It does not include a developer private key. If that command entry is disabled on a camera, connecting to its hotspot alone is insufficient; an authorized maintenance transport is still required.

## Validation status

Offline acceptance covers source regression tests, interrupted-transfer/Holder-commit fault injection, ARM64 helper compilation, generated-image checks and desktop packaging. Windows worker replay on a Mac substitutes host executables and a test credential store; it is not Windows native acceptance. Offline results do not establish a successful real-camera upgrade.

## Consumed package cleanup

When the updater is idle and stopped for a new attempt or boot cleanup, OpenX6 releases its staging bind and deletes the exact consumed `.openx6-consumed-<token>.bin` input and `.openx6-stage-<token>` copy recorded for this installation. Input deletion checks the digest and file identity; SD cleanup checks the card identity. No permanent hash-suffixed archive is made. Active native sessions, changed files, other cards, symlinks and a new visible firmware package are not deleted. Cleanup can retry after interruption and does not redispatch installation. Native session completion alone is not a claim that a third-party firmware installed successfully.

This cleanup runs in the booted OpenX6 system. An arbitrary third-party firmware which removes OpenX6 cannot be assumed to run this service; its retained files may still need manual cleanup. Historical hash-suffixed archives are not swept indiscriminately.

## Factory encrypted firmware: two confirmations remain

SD factory encrypted c9 MWFI inputs still show both on-camera warning pages before copying/handoff. Cancellation or timeout stops the request; an unchanged cancelled card file does not repeatedly prompt. The phone App upload endpoint also requires both on-camera answers before accepting its body. A new random challenge is used for each screen. Confirming both permits the native upload/install path; the native updater still authenticates the factory package. Plain OpenX6 and third-party packages do not acquire this factory-warning requirement. The desktop plaintext installation assistant rejects encrypted packages instead of bypassing these warnings.

This redesigned path is an offline candidate until device acceptance. Cross-version root transport availability and the device's native upgrade execution have not been newly demonstrated by host tests.
