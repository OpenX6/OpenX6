# RAW record-index synthetic fixtures

These five tiny .x6b files contain synthetic payloads produced by the real paired/single writer with forced partial writev and EINTR. They are structural test data, not camera footage or image-quality samples. Matching logs include the committed-record index journal. The paired files exercise profiles 30/50/60; single0/single1 exercise both channel masks.

Original generation and byte-for-byte baseline comparison: work/raw-frame-index-20261128/native_harness.py in the firmware development workspace. Run tests/test_raw_frame_index.py for record-header/index checks.
