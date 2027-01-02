from .runtime import *
from .studio import Studio
from .diagnostics import Diagnostics
from datetime import datetime

PAGES = [
    "Dashboard",
    "Button Assignment",
    "Macro Studio",
    "Profiles",
    "Performance",
    "Lighting",
    "Diagnostics",
    "Settings",
    "Help and About",
]


class Window(QMainWindow, Runtime):
    @property
    def c(self):
        return self.store.c

    def __init__(self, store):
        super().__init__()
        self.store = store
        self.initialize()
        self.errors = []
        self.loading = True
        self.setWindowTitle("ZK-M109 Pro")
        self.resize(1210, 830)
        self.setMinimumSize(840, 560)
        self.setWindowIcon(QIcon(str(ASSETS / "mark.ico")))
        self.stack = QStackedWidget()
        self.title = label("Dashboard", "title")
        self.status = label("○  Disconnected")
        self.devices = combo([])
        self.devices.currentIndexChanged.connect(self.choose_device)
        self.active = combo([])
        self.active.textActivated.connect(self.activate)
        self.togglebtn = btn("Enable remapping", self.enable_from_ui, True)
        self.modeinfo = label("", "muted")
        self.stopkey = label("Emergency stop offline", "muted")
        self.nav = []
        for i, name in enumerate(PAGES):
            b = btn(
                ["◈", "↖", "▷", "▤", "⌁", "☼", "⊙", "⚙", "ⓘ"][i] + "    " + name,
                lambda i=i: self.go(i),
            )
            b.setObjectName("nav")
            b.setCheckable(True)
            self.nav.append(b)
        logo = QLabel()
        logo.setPixmap(self.windowIcon().pixmap(36, 36))
        rail = box(
            row(logo, label("ZK-M109", "brand"), label("PRO", "blue")),
            self.status,
            self.devices,
            *self.nav,
            None,
            self.stopkey,
            self.modeinfo,
            self.togglebtn,
            label("v0.9.19   /   Windows x64", "muted"),
            card=True,
        )
        rail.setObjectName("rail")
        rail.setFixedWidth(228)
        self.active.setMinimumWidth(158)
        body = box(
            row(self.title, None, "Active profile", self.active, btn("Stop all", self.stop)),
            self.stack,
        )
        body.layout().setContentsMargins(18, 22, 28, 20)
        self.setCentralWidget(row(rail, body))
        self.diag = Diagnostics(self)
        self.studio = Studio(self)
        for page in [
            self.dashboard(),
            self.assignment(),
            self.studio,
            self.profiles(),
            self.performance(),
            self.lighting(),
            self.diag,
            self.preferences(),
            self.help(),
        ]:
            sc = QScrollArea()
            sc.setWidgetResizable(True)
            sc.setWidget(page)
            self.stack.addWidget(sc)
        self.exiting = False
        self.tray = QSystemTrayIcon(self.windowIcon(), self)
        self.menu = QMenu(self)
        self.tray.setContextMenu(self.menu)
        self.tray.activated.connect(
            lambda reason: self.reveal() if reason == QSystemTrayIcon.Trigger else None
        )
        if QSystemTrayIcon.isSystemTrayAvailable():
            self.tray.show()
        self.refresh()
        self.go(0)
        if self.c["geometry"]:
            self.restoreGeometry(QByteArray.fromHex(self.c["geometry"].encode()))
        if store.error:
            self.log(store.error)

    def go(self, i):
        self.stack.setCurrentIndex(i)
        self.title.setText(PAGES[i])
        for j, b in enumerate(self.nav):
            b.setChecked(i == j)
        page = self.stack.currentWidget()
        effect = QGraphicsOpacityEffect(page)
        page.setGraphicsEffect(effect)
        anim = QPropertyAnimation(effect, b"opacity", page)
        anim.setDuration(130)
        anim.setStartValue(0.65)
        anim.setEndValue(1.0)
        anim.finished.connect(
            lambda: page.setGraphicsEffect(None) if page.graphicsEffect() == effect else None
        )
        anim.start(QAbstractAnimation.DeleteWhenStopped)

    def dashboard(self):
        self.mouse = Mouse(self.pick)
        self.listing = QListWidget()
        self.listing.itemClicked.connect(lambda item: self.pick(BUTTONS[self.listing.row(item)]))
        self.listing.setMinimumSize(290, 396)
        self.listing.setSpacing(4)
        self.devices.setPlaceholderText("No device selected")
        self.recent = label("No recent errors", "muted")
        self.caps = label("Offline editing   •   Hardware status unavailable", "muted")
        return box(
            row(
                box(
                    label("ZK-M109   /   Wired USB", "sub"),
                    self.caps,
                    self.mouse,
                    row("TOP", None, "THUMB SIDE"),
                    label("Blue   Supported signals     •     Amber   Unverified", "blue"),
                    card=True,
                ),
                box(
                    row(
                        label("Assignments", "sub"),
                        None,
                        btn("Edit", lambda: self.pick(self.mouse.selected)),
                    ),
                    self.listing,
                    card=True,
                ),
            ),
            box(
                row(
                    self.recent,
                    btn("Diagnostics", lambda: self.go(6)),
                    btn("Stop remapping", self.stop),
                ),
                card=True,
            ),
        )

    def pick(self, b):
        self.buttons.setCurrentText(b)
        self.go(1)
        self.binding()

    def assignment(self):
        self.mapmouse = Mouse(self.pick)
        self.buttons = combo(BUTTONS)
        self.buttons.setCurrentText("G2")
        self.trigger = combo(TRIGGERS)
        self.partner = combo(BUTTONS)
        self.act = combo(ACTIONS)
        self.arg = combo([])
        self.arg.setEditable(True)
        self.recKey = QKeySequenceEdit()
        self.recKey.setMaximumSequenceLength(1)
        self.recKey.keySequenceChanged.connect(self.shortcut)
        self.browse = row(
            btn("File or app", lambda: self.arg.setEditText(QFileDialog.getOpenFileName(self)[0])),
            btn("Folder", lambda: self.arg.setEditText(QFileDialog.getExistingDirectory(self))),
        )
        self.desc = label("", "muted")
        self.applybtn = btn("Apply assignment", self.assign, True)
        self.apply_on = btn("Apply and enable", lambda: self.assign(enable=True), True)
        self.direct_btn = btn("Save and start G2–G4", lambda: self.assign(direct=True), True)
        self.only = QCheckBox("Remove other triggers for this button")
        self.conflicts = label("", "muted")
        for w in [self.trigger, self.buttons, self.partner]:
            w.currentIndexChanged.connect(self.binding)
        self.act.currentIndexChanged.connect(self.args)
        edit = box(
            label("Control", "sub"),
            self.buttons,
            self.desc,
            row(self.trigger, self.partner),
            "Action",
            self.act,
            self.arg,
            self.recKey,
            self.browse,
            self.conflicts,
            self.only,
            row(self.applybtn, self.apply_on),
            self.direct_btn,
            row(
                btn("Identify G3", self.diag.identify_g3), btn("Check G2–G4", self.diag.check_keys)
            ),
            row(btn("Reset button", self.reset_button), btn("Calibrate", self.diag.calibrate)),
            None,
            card=True,
        )
        edit.setMinimumWidth(332)
        return box(
            row(box(self.mapmouse, card=True), edit),
            box(
                "Simple Single actions run immediately. Double and Triple wait for more taps. Hold keeps keys and clicks down until release. Long volume repeats. Other Long actions fire once. Combo needs overlapping presses. Enable remapping, then test in a different app. This window passes inputs through.",
                row(
                    btn("Undo", self.undo),
                    btn("Redo", lambda: self.undo(True)),
                    None,
                    btn("Timing settings", lambda: self.go(7)),
                ),
                card=True,
            ),
        )

    def shortcut(self):
        if self.act.currentText() != "Shortcut":
            return
        s = self.recKey.keySequence().toString(QKeySequence.PortableText).replace("Meta", "Win")
        if s:
            self.arg.setEditText(s)

    def args(self):
        k = self.act.currentText()
        self.recKey.clear()
        self.arg.clear()
        values = {
            "Macro": self.c["macros"],
            "Profile": self.c["profiles"],
            "Temporary profile": self.c["profiles"],
            "Snippet": self.c["snippets"],
            "Toggle button": BUTTONS,
            "Shortcut": KEYS,
        }
        if k in values:
            self.arg.addItems(list(values[k]))
        self.arg.setVisible(k in values or k in ["Text", "Open path", "Website"])
        self.browse.setVisible(k == "Open path")
        self.recKey.setVisible(k == "Shortcut")
        self.arg.lineEdit().setPlaceholderText("https://…" if k == "Website" else "Enter value")

    def target(self):
        t = self.trigger.currentText()
        return self.buttons.currentText(), t + (
            " " + self.partner.currentText() if t == "Combo" else ""
        )

    def binding(self):
        b, t = self.target()
        c = self.c
        p = c["profiles"][c["active"]]
        self.partner.setVisible(t.startswith("Combo"))
        for w in [self.mouse, self.mapmouse]:
            w.selected = b
            w.display(c)
        self.listing.setCurrentRow(BUTTONS.index(b))
        a = p.get(b, {}).get(t, ["Original", ""])
        self.act.setCurrentText(a[0])
        self.args()
        self.arg.setCurrentText(a[1])
        self.desc.setText(
            ("Original supports G2–G4 edits. " if c["active"] == "Original" else "")
            + SIGNAL_NAMES.get(
                c["signals"].get(b), c["signals"].get(b, "No distinct signal confirmed")
            )
            + "  /  "
            + summary(c, b)
        )
        can_edit = b in c["signals"] and (c["active"] != "Original" or b in SIDE_KEYS)
        self.direct_btn.setVisible(b in SIDE_KEYS and t in ("Single", "Double", "Triple", "Long"))
        self.direct_btn.setEnabled(can_edit)
        self.applybtn.setEnabled(can_edit)
        self.apply_on.setEnabled(can_edit)
        self.only.setChecked(False)
        conflicts = [key for key in p.get(b, {}) if key != t]
        conflicts += ["Combo with " + key for key, rules in p.items() if "Combo " + b in rules]
        self.only.setVisible(can_edit and bool(conflicts))
        self.conflicts.setVisible(can_edit and bool(conflicts))
        self.conflicts.setText("Also active on this button • " + ", ".join(conflicts))

    def assign(self, enable=False, direct=False):
        c = deepcopy(self.c)
        b, t = self.target()
        p = c["profiles"][c["active"]]
        k = self.act.currentText()
        v = self.arg.currentText()
        if (
            (b == "Left" or t == "Combo Left")
            and k != "Original"
            and not ask(
                self,
                "This affects left click in other apps. Emergency stop is "
                + c["hotkeys"][3]
                + ". Continue?",
            )
        ):
            return
        if self.only.isChecked():
            if not ask(
                self, "Remove all other triggers and combinations for " + b + " in this profile?"
            ):
                return
            p.pop(b, None)
            for rules in p.values():
                rules.pop("Combo " + b, None)
        if k == "Original":
            p.get(b, {}).pop(t, None)
        else:
            if k == "Open path":
                check(Path(v).is_absolute() and Path(v).exists(), "Choose an existing path")
            if k in ["Profile", "Temporary profile", "Macro", "Snippet"]:
                check(self.arg.findText(v) >= 0, "Choose an existing item")
            if k == "Macro" and self.c["macros"][v]["mode"] == "While held":
                check(
                    t == "Single" and not b.startswith("Scroll"), "Use Single on a physical button"
                )
            p.setdefault(b, {})[t] = [k, v]
        was_gkeys = self.gkey_mode
        resume = (
            self.enabled
            and not self.gkey_mode
            and any(m and key in c["signals"] for key, m in p.items())
        )
        self.commit(c, keep_wheel=not direct)
        if self.auto_routes:
            self.statusBar().showMessage("Saved • Auto switching active", 5000)
            return
        if direct or (
            was_gkeys == "Direct G-keys"
            and b in SIDE_KEYS
            and t in ("Single", "Double", "Triple", "Long")
            and k != "Original"
        ):
            self.start_direct()
            return
        if was_gkeys == "Auto":
            self.statusBar().showMessage("Saved • Restart auto switch in Profiles.", 9000)
            if enable:
                self.start_direct(automatic=True)
            return
        if was_gkeys == "Direct G-keys":
            self.statusBar().showMessage(
                "Saved • Direct G-keys stopped. Use Enable remapping for other buttons.", 9000
            )
            if enable:
                self.enable_from_ui()
            return
        if was_gkeys:
            self.statusBar().showMessage("Saved • Restart Windows G-keys in Diagnostics", 9000)
            if enable:
                self.start_gkeys()
            return
        if resume:
            self.toggle()
        elif enable and k != "Original":
            self.enable_from_ui()
        self.statusBar().showMessage(
            (
                "Saved • Test in another app"
                if self.enabled
                else "Saved • Click Enable remapping to use this assignment"
            ),
            9000,
        )

    def reset_button(self):
        if ask(self, "Clear every trigger on this button?"):
            c = deepcopy(self.c)
            b = self.buttons.currentText()
            p = c["profiles"][c["active"]]
            p.pop(b, None)
            for m in p.values():
                m.pop("Combo " + b, None)
            self.commit(c, keep_wheel=True)

    def update_game_label(self):
        values = []
        for button in SIDE_KEYS:
            kind, value = (
                self.c["profiles"]["Gaming"].get(button, {}).get("Single", ("Original", ""))
            )
            values.append(value if kind == "Shortcut" else kind)
        self.game_summary.setText(
            "Gaming    •    " + "   /   ".join(values) + f"    •    {len(self.games)} games"
        )

    def edit_games(self):
        self.edit_presses("Gaming")

    def edit_presses(self, name):
        from core.automatic import DEFAULT_GAMES
        from core.direct import PRESS_TYPES, check_press

        check(name in self.c["profiles"], "Select a profile first.")
        d = QDialog(self)
        d.setWindowTitle("Edit " + name)
        layout = QVBoxLayout(d)
        layout.addWidget(label(name + "   /   Button actions", "sub"))
        layout.addWidget(
            label(
                "Choose an action or type a shortcut such as Ctrl+Shift+S. Clear all four cells to pass a button through.",
                "muted",
            )
        )
        grid = QGridLayout()
        layout.addLayout(grid)
        for col, title in enumerate(("1 press", "2 presses", "3 presses", "Long press"), 1):
            grid.addWidget(label(title, "muted"), 0, col)
        fields = {}
        actions = ["Unassigned", "Disable", *CLICKS, "Double click", *PRESETS]
        for i, b in enumerate(SIDE_KEYS, 1):
            grid.addWidget(label(b, "sub"), i, 0)
            for col, t in enumerate(PRESS_TYPES, 1):
                kind, value = self.c["profiles"][name].get(b, {}).get(t, ("Unassigned", ""))
                field = combo(actions + list(KEYS))
                field.setObjectName(b + t)
                field.setEditable(True)
                field.setInsertPolicy(QComboBox.NoInsert)
                field.setMinimumWidth(172)
                field.setCurrentText(
                    value if kind == "Shortcut" else kind if kind in actions else "Keep existing"
                )
                field.setToolTip(f"{b} • {t} • {kind} {value}")
                fields[b, t] = field
                grid.addWidget(field, i, col)
        layout.addWidget(
            label(
                "Auto switch • Hold for 0.4 s. Long volume actions repeat until release. Extra taps delay shorter actions.",
                "muted",
            )
        )
        games = QListWidget()
        games.setSelectionMode(QAbstractItemView.ExtendedSelection)
        games.setSortingEnabled(True)
        games.addItems(sorted(self.games))

        def add():
            files, _ = QFileDialog.getOpenFileNames(
                d, "Select game executables", "", "Windows apps (*.exe)"
            )
            for path in files:
                name = Path(path).name.casefold()
                if name.endswith(".exe") and not games.findItems(name, Qt.MatchExactly):
                    games.addItem(name)

        def remove():
            for item in games.selectedItems():
                games.takeItem(games.row(item))

        def reset():
            games.clear()
            games.addItems(sorted(DEFAULT_GAMES))

        if name == "Gaming":
            layout.addWidget(
                label("Match games by executable name. Files are never launched.", "muted")
            )
            games.setMaximumHeight(105)
            layout.addWidget(games)
            layout.addWidget(
                row(
                    btn("Add game", add), btn("Remove selected", remove), btn("Default list", reset)
                )
            )
        warning = label("", "muted")
        layout.addWidget(warning)

        def save():
            c = deepcopy(self.c)
            profile = c["profiles"][name]
            try:
                for (b, t), field in fields.items():
                    value = field.currentText().strip()
                    if value == "Keep existing":
                        continue
                    if value in ("", "Unassigned"):
                        profile.get(b, {}).pop(t, None)
                        if not profile.get(b):
                            profile.pop(b, None)
                        continue
                    pair = [value, ""] if value in actions else ["Shortcut", value]
                    check_press(c, b, *pair)
                    profile.setdefault(b, {})[t] = pair
                validate(c)
            except ValueError as exc:
                warning.setText(str(exc))
                return
            if name == "Gaming":
                self.games = frozenset(games.item(i).text() for i in range(games.count()))
                self.save_auto_boot()
            self.commit(c, keep_wheel=True)
            d.hide()
            d.accept()
            self.statusBar().showMessage(
                "Saved • "
                + name
                + (
                    " • Auto switch on"
                    if self.auto_routes
                    else " • Start auto switch to use these actions"
                ),
                6000,
            )

        layout.addWidget(row(None, btn("Cancel", d.reject), btn("Save " + name, save, True)))
        d.exec()

    def profiles(self):
        self.auto_label = label("Off • The selected profile is your fallback.", "muted")
        self.background_media = QCheckBox("Use Media during background playback")
        self.auto_boot = QCheckBox("Enable profile switching at startup")
        self.auto_file = self.store.path.with_name("auto-switch.json")
        try:
            pref = read(self.auto_file)
            check(type(pref) == dict)
        except Exception:
            pref = {}
        from core.automatic import DEFAULT_GAMES

        saved = pref.get("games")
        self.games = (
            frozenset(
                x.casefold() for x in saved if isinstance(x, str) and x.lower().endswith(".exe")
            )
            if isinstance(saved, list)
            else DEFAULT_GAMES
        )
        self.game_summary = label("", "muted")
        self.wheel_switch = QCheckBox(
            "Wheel click switches profiles on all mice • Once for next, twice for previous"
        )
        self.wheel_switch.setChecked(pref.get("wheel") is not False)
        self.wheel_switch.clicked.connect(self.save_auto_boot)
        self.background_media.setChecked("wheel" in pref and pref.get("background") is True)
        self.auto_boot.setChecked(pref.get("enabled") is True)
        self.auto_boot.clicked.connect(self.set_auto_boot)
        self.background_media.clicked.connect(self.save_auto_boot)
        self.auto_start = btn("Start auto switch", lambda: self.start_direct(automatic=True), True)
        self.names = QListWidget()
        self.names.setMinimumHeight(215)
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search profiles")
        self.search.textChanged.connect(self.filter_profiles)
        self.snips = combo([])
        return box(
            box(
                row(label("Auto switch • G2 / G3 / G4", "sub"), None, self.auto_start),
                "Customize G2, G3 and G4 for one, two or three presses and a long press.",
                row(
                    btn("Edit Media", lambda: self.edit_presses("Media"), True),
                    btn("Edit Documents", lambda: self.edit_presses("Documents"), True),
                    btn("Edit Gaming", self.edit_games),
                ),
                self.game_summary,
                self.wheel_switch,
                self.auto_boot,
                self.background_media,
                self.auto_label,
                card=True,
            ),
            box(
                row(
                    self.search,
                    btn(
                        "Edit selected",
                        lambda: self.edit_presses(
                            self.names.currentItem().text() if self.names.currentItem() else ""
                        ),
                    ),
                    btn("New profile", lambda: self.manage("profiles", "New"), True),
                ),
                self.names,
                *[
                    row(
                        *[
                            btn(
                                k,
                                lambda k=k: self.manage(
                                    "profiles",
                                    k,
                                    (
                                        self.names.currentItem().text()
                                        if self.names.currentItem()
                                        else None
                                    ),
                                ),
                            )
                            for k in group
                        ]
                    )
                    for group in [
                        ["Activate", "Rename", "Duplicate", "Delete", "Reset"],
                        ["Import", "Export", "Reset all profiles"],
                    ]
                ],
                "Edit selected opens all four press actions. Reset Original to return to unassigned buttons.",
                card=True,
            ),
            box(
                label("Text snippets", "sub"),
                row(
                    self.snips,
                    *[
                        btn(k, lambda k=k: self.manage("snippets", k, self.snips.currentText()))
                        for k in ["New", "Edit", "Delete"]
                    ],
                ),
                card=True,
            ),
        )

    def filter_profiles(self):
        for i in range(self.names.count()):
            item = self.names.item(i)
            item.setHidden(self.search.text().casefold() not in item.text().casefold())

    def manage(self, group, k, n=None):
        c = deepcopy(self.c)
        d = c[group]
        if k == "Reset all profiles":
            if not ask(self, "Replace all profiles with the defaults?"):
                return
            c.update(profiles=defaults()["profiles"], active="Original")
        elif k == "Import":
            f = choose(self)
            if not f:
                return
            obj = read(f)
            check(obj["type"] == group)
            n = obj["name"]
            nameok(n)
            check(n not in d, "Name already exists. Rename the existing item first.")
            (macro if group == "macros" else profile)(obj["data"])
            if group == "profiles":
                profile(obj["data"])
                check(
                    all(
                        a[0] not in ["Open path", "Website", "Terminal", "Browser"]
                        for m in obj["data"].values()
                        for a in m.values()
                    ),
                    "External launches require local assignment.",
                )
            if not ask(self, "Import " + n + "? Review all actions before enabling them."):
                return
            d[n] = obj["data"]
        elif k == "New":
            n, ok = QInputDialog.getText(self, "Create", "Name")
            if not ok:
                return
            nameok(n)
            check(n not in d, "Name in use")
            d[n] = {}
            if group == "snippets":
                k = "Edit"
            else:
                c["active"] = n
        else:
            check(n in d, "Choose an item first")
            if k == "Activate":
                return self.activate(n)
            if k == "Export":
                f = choose(self, True)
                if f:
                    write(f, dict(type=group, name=n, data=d[n]))
                return
            if k in ["Rename", "Delete"] and group == "profiles":
                check(n not in BUILTINS, "Built-in profile. Duplicate it first.")
            if k in ["Rename", "Duplicate"]:
                new, ok = QInputDialog.getText(
                    self, k, "Name", text=n + " copy" if k == "Duplicate" else n
                )
                if not ok:
                    return
                nameok(new)
                check(new not in d, "Name in use")
                if k == "Rename":
                    rename(c, group, n, new)
                else:
                    d[new] = deepcopy(d[n])
            if k in ["Delete", "Reset"]:
                if not ask(self, k + " " + n + "?"):
                    return
                if k == "Reset":
                    d[n] = defaults()["profiles"].get(n, {})
                else:
                    del d[n]
                    if group == "profiles" and n == c["active"]:
                        c["active"] = "Original"
        if k == "Edit":
            text, ok = QInputDialog.getMultiLineText(self, "Snippet", "Text", d[n] or "")
            if not ok:
                return
            d[n] = text
        self.commit(c, keep_wheel=group == "profiles" and k != "Import")

    def activate(self, n):
        c = deepcopy(self.c)
        c["active"] = n
        resume = (
            self.enabled
            and not self.gkey_mode
            and any(m and key in c["signals"] for key, m in c["profiles"][n].items())
        )
        self.commit(c, keep_wheel=True)
        if resume:
            self.toggle()

    def performance(self):
        self.params = [
            spin(1, 20, 10),
            QCheckBox(),
            spin(-1, 1000, 3),
            spin(-1, 1000, 3),
            spin(100, 5000, 500),
            QCheckBox(),
        ]
        self.applyperf = btn("Apply to Windows", lambda: self.ossettings(True), True)
        self.applyperf.setEnabled(False)
        return box(
            box(
                label("Windows pointer settings", "sub"),
                "These changes affect all pointing devices and persist after exit. Read current settings first. −1 means one page.",
                *[
                    row(s, w)
                    for s, w in zip(
                        [
                            "Pointer speed",
                            "Enhance pointer precision",
                            "Vertical scroll lines",
                            "Horizontal scroll characters",
                            "Double-click interval (ms)",
                            "Primary button on right",
                        ],
                        self.params,
                    )
                ],
                row(btn("Read current settings", self.ossettings), self.applyperf),
                card=True,
            ),
            box(
                label("Sensor and onboard memory", "sub"),
                "DPI readout, stages, cycle programming, polling controls and onboard profiles remain unverified. Windows pointer speed does not change sensor DPI.",
                btn("Measure observed frequency", lambda: self.go(6)),
                card=True,
            ),
            None,
        )

    def ossettings(self, save=False):
        check(self.native, "Requires Windows")
        if save and ask(self, "Apply these system-wide settings?"):
            win.settings(
                [w.isChecked() if isinstance(w, QCheckBox) else w.value() for w in self.params]
            )
        for w, v in zip(self.params, win.settings()):
            if isinstance(w, QCheckBox):
                w.setChecked(v)
            else:
                w.setValue(-1 if v == 4294967295 else v)
        self.applyperf.setEnabled(True)

    def lighting(self):
        self.lightlog = QPlainTextEdit()
        self.lightlog.setReadOnly(True)
        self.lightlog.setMaximumBlockCount(150)
        return box(
            box(
                label("Lighting   /   Unverified", "sub"),
                "Lighting may be managed internally. No known output command is safe to send. Press lighting and DPI separately. Compare any available vendor reports below. Windows may expose only translated input.",
                self.lightlog,
                btn("Open Diagnostics", lambda: self.go(6)),
                card=True,
            )
        )

    def preferences(self):
        self.mode = combo(["Mouse Only", "Shared Input"])
        self.mode.activated.connect(self.switch)
        self.options = [
            QCheckBox(s)
            for s in [
                "Light theme",
                "Also hide in tray when minimized",
                "Action notifications",
                "Start with Windows • Open in system tray",
            ]
        ]
        self.startup = self.options[-1]
        self.timing = {k: spin(20, 5000, v) for k, v in TIMES.items()}
        self.keys = [QLineEdit() for _ in range(4)]
        return box(
            box(
                row(label("Input mode", "sub"), self.mode),
                "Mouse Only monitors the selected device. Shared Input affects other mice and matching physical keypad keys. Enable remapping separately.",
                *self.options,
                card=True,
            ),
            row(
                box(
                    label("Timing   /   ms", "sub"),
                    *[row(s, w) for s, w in self.timing.items()],
                    card=True,
                ),
                box(
                    label("Global shortcuts", "sub"),
                    *[
                        row(s, w)
                        for s, w in zip(
                            ["Remap", "Profiles", "Show / hide", "Emergency"], self.keys
                        )
                    ],
                    btn("Find emergency shortcut", self.fix_emergency),
                    card=True,
                ),
            ),
            row(
                btn("Save settings", self.saveprefs, True),
                btn("Undo", self.undo),
                btn("Redo", lambda: self.undo(True)),
                btn("Clear logs", self.clearlogs),
            ),
            box(
                label("Local recovery", "sub"),
                row(
                    *[
                        btn(k, lambda k=k: self.recovery(k))
                        for k in ["Export backup", "Restore file", "Factory reset"]
                    ]
                ),
                row(
                    *[
                        btn(k, lambda k=k: self.recovery(k))
                        for k in ["Mark working", "Restore working", "Previous save"]
                    ]
                ),
                card=True,
            ),
        )

    def fix_emergency(self):
        check(self.native, "Emergency shortcuts require Windows.")
        check(
            not self.enabled and not self.studio.rec and not self.player.rows,
            "Press Stop all first.",
        )
        c = deepcopy(self.c)
        keys = c["hotkeys"]
        if 104 not in self.native.ids and self.native.hotkeys(keys):
            self.state()
            return True
        candidate = self.native.emergency_candidate(keys)
        if not candidate:
            self.go(7)
            self.keys[3].setFocus()
            self.keys[3].selectAll()
            raise ValueError(
                "No suggested shortcut is free. Enter a different Emergency shortcut and save settings."
            )
        reason = (
            "Windows could not register "
            if 104 not in self.native.ids
            else "Current emergency stop is "
        )
        if not ask(
            self,
            reason
            + keys[3]
            + ". Use "
            + candidate
            + " as the emergency stop and save this change?",
        ):
            return False
        if keys[3] == candidate:
            available = self.native.hotkeys(keys)
            self.state()
            check(available, "Shortcut no longer available. Try another emergency shortcut.")
            return True
        keys[3] = candidate
        self.commit(c)
        return 104 in self.native.ids

    def enable_from_ui(self):
        if not self.enabled:
            if self.c["active"] == "Original" and not any(self.c["profiles"]["Original"].values()):
                QMessageBox.information(
                    self,
                    "Choose a profile",
                    "Original keeps the mouse unchanged. Select Gaming, Productivity or your own profile first.",
                )
                return
            if self.native and 104 not in self.native.ids:
                if not self.fix_emergency():
                    return
            if not self.shared:
                self.switch(1)
                if not self.shared:
                    return
        self.toggle()

    def switch(self, i):
        self.stop()
        self.shared = bool(
            i
            and ask(
                self,
                "Shared Input can suppress buttons on ALL mice and keypad keys on physical keyboards. Allow for this session?",
            )
        )
        self.mode.setCurrentIndex(int(self.shared))
        self.state()

    def saveprefs(self):
        c = deepcopy(self.c)
        c["times"] = {k: w.value() for k, w in self.timing.items()}
        c["hotkeys"] = [w.text() for w in self.keys]
        for k, w in zip(["light", "tray", "notify"], self.options):
            c[k] = w.isChecked()
        validate(c)
        self.commit(c)
        if self.native:
            if 104 not in self.native.ids:
                self.native.hotkeys(self.c["hotkeys"])
                self.state()
            win.startup(self.startup.isChecked())

    def recovery(self, k):
        if k == "Export backup":
            f = choose(self, True)
            if f:
                write(f, self.c)
            return
        if k == "Mark working":
            if not self.store.good.exists() or ask(self, "Replace the working snapshot?"):
                write(self.store.good, self.c)
            return
        if not ask(
            self, "Replace current settings and library? Only restore your own trusted backups."
        ):
            return
        if k == "Factory reset":
            c = defaults()
            if self.native:
                win.startup(False)
                self.startup.setChecked(False)
        else:
            path = {"Restore working": self.store.good, "Previous save": self.store.back}.get(
                k
            ) or choose(self)
            if not path:
                return
            c = validate(read(path))
        self.shared = False
        self.mode.setCurrentIndex(0)
        self.commit(c)

    def help(self):
        self.logs = QPlainTextEdit()
        self.logs.setReadOnly(True)
        return box(
            box(
                label("ZK-M109 Pro   /   0.9.19", "sub"),
                "1. Connect the mouse and select it in the sidebar. In Diagnostics, check each press and release. Use Set up G2–G4 to learn the three side keys.",
                "2. Select Productivity, Gaming or a custom profile. Click a hotspot, choose an action and apply. Use shortcuts like Ctrl+Shift+S, F5 or Pad2.",
                "3. For global suppression, select Shared Input in Settings. Enable remapping and test outside this window. Use Stop all to recover.",
                "4. In Macro Studio, enter a name, record or add steps, then save. Use Repeat with a count and End repeat. Movement uses absolute desktop pixels.",
                label("Troubleshooting", "sub"),
                "Missing inputs? Check the USB port, Num Lock and collection list. Windows may isolate interfaces. Avoid elevated targets. If a shortcut fails, reassign it in Settings. Emergency stop disables hooks and playback. Exit from the tray to release the app.",
                self.logs,
                btn("Clear logs", self.clearlogs),
                card=True,
            )
        )

    def clearlogs(self):
        if ask(self, "Clear session logs?"):
            self.errors.clear()
            self.logs.clear()
            self.recent.setText("No recent errors")
            self.diag.clear()
            self.lightlog.clear()

    def log(self, s):
        self.errors = (self.errors + [datetime.now().strftime("%H:%M:%S") + "   " + s])[-100:]
        self.logs.setPlainText("\n".join(self.errors))
        self.recent.setText(s)

    def commit(self, c, *, keep_wheel=False):
        resume = bool(
            keep_wheel and self.auto_routes and self.enabled and self.c["hotkeys"] == c["hotkeys"]
        )
        self.stop()
        validate(c)
        changed = self.c["hotkeys"] != c["hotkeys"]
        if changed and self.native:
            previous_ids = set(self.native.ids)
            self.native.hotkeys(c["hotkeys"])
            # An unrelated, already unavailable shortcut must not block repairing Stop.
            failed = [
                s
                for i, s in enumerate(c["hotkeys"], 101)
                if i not in self.native.ids
                and (i == 104 or i in previous_ids or s != self.c["hotkeys"][i - 101])
            ]
            if failed:
                self.native.hotkeys(self.c["hotkeys"])
                self.state()
                raise ValueError(
                    "Windows could not register " + ", ".join(failed) + ". Choose another shortcut."
                )
        try:
            self.store.commit(c)
        except Exception:
            if changed and self.native:
                self.native.hotkeys(self.c["hotkeys"])
            raise
        self.refresh()
        if resume:
            self.start_direct(automatic=True, resume=True)

    def undo(self, redo=False):
        self.stop()
        self.store.travel(redo)
        self.refresh()
        if self.native:
            self.native.hotkeys(self.c["hotkeys"])
            self.state()

    def refresh(self):
        self.update_game_label()
        c = self.c
        self.setStyleSheet(theme(c["light"]))
        self.active.clear()
        self.active.addItems(list(c["profiles"]))
        self.active.setCurrentText(c["active"])
        self.names.clear()
        self.names.addItems(list(c["profiles"]))
        self.names.setCurrentRow(self.active.currentIndex())
        self.filter_profiles()
        self.snips.clear()
        self.snips.addItems(list(c["snippets"]))
        self.listing.clear()
        for b in BUTTONS:
            s = b + "     ·     " + summary(c, b)
            item = QListWidgetItem(s)
            item.setToolTip(s)
            self.listing.addItem(item)
            if b not in c["signals"]:
                item.setForeground(QColor("#b37617" if c["light"] else "#f6b953"))
        self.binding()
        self.state()
        self.studio.refresh()
        for k, w in zip(["light", "tray", "notify"], self.options):
            w.setChecked(c[k])
        for k, w in self.timing.items():
            w.setValue(c["times"][k])
        for v, w in zip(c["hotkeys"], self.keys):
            w.setText(v)
        self.menu.clear()
        for title, fn in [
            ("Show", self.reveal),
            ("Toggle remapping", self.toggle),
            ("Emergency stop", self.stop),
        ]:
            self.menu.addAction(title, fn)
        sub = self.menu.addMenu("Profiles")
        for n in c["profiles"]:
            sub.addAction(n, lambda checked=False, n=n: self.activate(n))
        self.menu.addAction("Exit", self.exit_app)

    def wizard(self):
        d = QDialog(self)
        d.setWindowTitle("Welcome to ZK-M109 Pro")
        w = combo(BUILTINS)
        QVBoxLayout(d).addWidget(
            box(
                label("Choose a starting profile", "title"),
                "Original starts empty. Productivity adds editing shortcuts. Gaming uses Q, E and R. Remapping starts off.",
                w,
                btn("Continue", d.accept, True),
                card=True,
            )
        )
        if d.exec():
            self.activate(w.currentText())
            self.go(6)

    def exit_app(self):
        self.exiting = True
        QApplication.quit()

    def closeEvent(self, e):
        self.studio.finish(False)
        if not self.exiting and self.tray.isVisible():
            e.ignore()
            self.hide()
        else:
            super().closeEvent(e)

    def changeEvent(self, e):
        super().changeEvent(e)
        if (
            e.type() == QEvent.WindowStateChange
            and self.isMinimized()
            and self.c["tray"]
            and self.tray.isVisible()
        ):
            self.hide()

    def shutdown(self):
        self.stop()
        self.tray.hide()
        if self.native:
            self.native.close()
        c = deepcopy(self.c)
        c["geometry"] = bytes(self.saveGeometry().toHex()).decode()
        write(self.store.path, c)
