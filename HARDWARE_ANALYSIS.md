# ZK-M109 evidence record

The base label identifies a wired ZK-M109 rated 5 V, 100 mA. Top and thumb photos show a split shell, wheel, red trigger, two inline switches, paired arrows and four G keys. There is no confirmed globe control. The inline order follows the DPI legend. The second Device Manager photo identifies HID VID_258A&PID_0028&REV_0100&MI_00, generic desktop mouse 01/02. Exclude the Dell 0A34 entry. Controller family, second interface and endpoints 81/82 remain user observations or hypotheses. Bus and address are transient.

No mouse.pcapng or report descriptor accompanied the upload. Tests use the supplied text only. In a keyboard array on usage page 07, usage 5B means keypad 3/Page Down (5C would be 4/End). In 01 00 5B 00 00 00 00 00 the byte offset could instead be a reserved field or another layout. Three reported transitions to 01 followed by zeros cannot establish a separate G4. Check descriptor report ID, offsets and logical ranges before decoding. Compare G3 and G4 with Num Lock both ways. Nonextended scans 4F/50/51 correspond to keypad 1/2/3 and End/Down/Page Down. Arrow order follows the user's proposed X2/X1.

07 01 B4 17 00, 07 01 B5 1F 00 and 07 01 B6 31 00 show changing bytes only. Compare isolated lighting presses, DPI cycles and idle samples. No semantic assignment is made. Standard Windows mouse and keyboard collections supply translated events. Only additional Raw HID collections may expose bytes. A leading byte is an ID only for numbered reports. No output or feature requests are sent. Click bursts cannot distinguish the trigger from normal clicks.

## Owner observations after testing

G1 reportedly slows movement. Red produces a double left click. G2 and G3 appeared under the previous G1 and G2 labels. The last reported label is ambiguous. The proposed Pad1/2/3 sequence now begins at G2 and the guided capture checks three distinct keypad signals using only the selected device. Timing does not identify Red.
