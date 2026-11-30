require "digest"

class JuhradialMx < Formula
  include Language::Python::Virtualenv

  desc "Radial menu and hardware controls for Logitech MX mice on Linux"
  homepage "https://github.com/JuhLabs/juhradial-mx"
  url "https://github.com/zany130/juhradial-mx/archive/ea773d51110c4bf56595a271b97ab750c0e2adf3.tar.gz"
  version "0.4.5-beta.7"
  sha256 "9b3d5c5f5a111ba5b97bce757df9fc339c8f3b47f97f5b4c8a574fe240cfa58a"
  license "GPL-3.0-or-later"
  revision 4

  depends_on "rust" => :build
  depends_on "certifi"
  depends_on "cryptography"
  depends_on "glib"
  depends_on "gtk4"
  depends_on "libadwaita"
  depends_on "libnotify"
  depends_on "libx11"
  depends_on :linux
  depends_on "pulseaudio"
  depends_on "py3cairo"
  depends_on "pygobject3"
  depends_on "pyqt"
  depends_on "python@3.15"
  depends_on "qtdeclarative"
  depends_on "qtsvg"
  depends_on "qtwayland"
  depends_on "wl-clipboard"
  depends_on "xclip"
  depends_on "xdotool"
  depends_on "zany130/juhradial-dev/gtk4-layer-shell"
  depends_on "zany130/juhradial-dev/playerctl"
  depends_on "zany130/juhradial-dev/ydotool"

  resource "setuptools" do
    url "https://files.pythonhosted.org/packages/ef/55/6dc6d6bb953bdfc52519a0059592c52b6e3b8ad51cf8256dffceb55b0610/setuptools-84.2.1-py3-none-any.whl"
    sha256 "ca140b45d5325a9478f880e351484f62fef15f336462e449ca0c03c873d589c2"
  end

  resource "poetry-core" do
    url "https://files.pythonhosted.org/packages/b7/25/7ed0a2ea4fe12f7fd0394387b5debbcd6fdbd06e5ac9daab96ba11471da8/poetry_core-2.5.0-py3-none-any.whl"
    sha256 "98ee465b66f7e14bb9fbe68fb5e00d0cff184f036993ec94610ae4b5612f3add"
  end

  resource "cython" do
    url "https://files.pythonhosted.org/packages/27/c1/b51acd1bb1f807c6a8b7ac3b2f1cd9b65bdea8a54daa4423e4bd4060c66d/cython-3.3.2-py3-none-any.whl"
    sha256 "93ebae3f7d1cd0ce5e49cdc8df2e83c54596fe2f1971767738efb78f43e4032b"
  end

  resource "charset-normalizer" do
    url "https://files.pythonhosted.org/packages/d2/0d/07ab8eb9b7015274353eac2add4067bde1ab1b51912bbae505392905eedd/charset_normalizer-3.5.3-py3-none-any.whl"
    sha256 "96e268b0cbda016ac519513294fcd17032264085b600abaac58b93049477e132"
  end

  resource "idna" do
    url "https://files.pythonhosted.org/packages/58/a2/bb081bab032533a855d44de1d56f8e8426114ff1ba5d1f07a438a0a654f8/idna-3.20-py3-none-any.whl"
    sha256 "ab7ae7122974553370f0bdb919e1a960b2cd1bc1ef0276416d896db81c14582c"
  end

  resource "urllib3" do
    url "https://files.pythonhosted.org/packages/92/9d/c4e665119135114480843e7ab388fa94d8480650450e6f8e26b70d323a4c/urllib3-2.8.0-py3-none-any.whl"
    sha256 "0cf3cae568d36aa9576b28dfb35f11328f1cb974ca7647d9475ebb86c75ac6e3"
  end

  resource "requests" do
    url "https://files.pythonhosted.org/packages/a0/f4/c67b0b3f1b9245e8d266f0f112c500d50e5b4e83cb6f3b71b6528104182a/requests-2.34.2-py3-none-any.whl"
    sha256 "2a0d60c172f83ac6ab31e4554906c0f3b3588d37b5cb939b1c061f4907e278e0"
  end

  resource "ifaddr" do
    url "https://files.pythonhosted.org/packages/9c/1f/19ebc343cc71a7ffa78f17018535adc5cbdd87afb31d7c34874680148b32/ifaddr-0.2.0-py3-none-any.whl"
    sha256 "085e0305cfe6f16ab12d72e2024030f5d52674afad6911bb1eee207177b8a748"
  end

  resource "zeroconf" do
    url "https://files.pythonhosted.org/packages/d6/dd/b1eb6a87dc0376289fb78c13231c4702797da49dd0da062c5d46a4cff865/zeroconf-0.154.0.tar.gz"
    sha256 "830315497af9bbd75924c2218cd3b64f0bde0e808ee316aabb5d9288836c0c43"
  end

  # Shared XDG source revision; keep the small Rust follow-up inline until upstreamed.
  patch :DATA

  SUPPORT_SHA256 = {
    "packaging/native_input.py"            => "ae2770c3dfa8713fbf343f59131389cb512144e5ac05837a6f3019a1cd93a2df",
    "packaging/homebrew/daemon-session.py" => "ba5dfe4802f32ea2417c6609af12306878a8605a057ddc61f9eb7560e7b3fd26",
    "packaging/homebrew/desktop.py"        => "8406092090e94cebb35b3518cfac2a95ed9214d2296e6025ef3c0f1278f2a8a9",
    "packaging/homebrew/overlay.sh"        => "97a81c426603bc196b6e5b771bb1d8a2ad70d6b73cc7475a7302037b178fd3ce",
    "packaging/homebrew/settings.sh"       => "4099b3ab0c78ac0477fb74e2f6242c8e182e091a3fbea32f9eb58ae2b1ad5983",
    "packaging/homebrew/check-runtime.py"  => "7b820165d8af69449a35dd978141d8e1526281796bb4d0b2e8df14ad7875d478",
  }.freeze

  def install
    ENV["CARGO_BUILD_JOBS"] = "4"
    system "cargo", "install", *std_cargo_args(path: "daemon", root: libexec)
    system "cargo", "test", "--locked", "--manifest-path", "crates/mx-keypad/Cargo.toml"
    mv libexec/"bin/juhradiald", libexec/"bin/juhradiald-real"

    venv = virtualenv_create(libexec, "python3.15", system_site_packages: false)
    ENV["SKIP_CYTHON"] = "1" # Zeroconf's supported pure-Python implementation.
    ENV["PIP_NO_INDEX"] = "1"
    resources.each { |resource| venv.pip_install resource, build_isolation: false }

    app = libexec/"share/juhradial"
    app.install Dir["overlay/*.py"], "overlay/flow", "overlay/locales", "assets"
    app.install "settings-qt"
    cp_r app/"settings-qt/assets/wheels", app/"assets/wheels"
    (app/"scripts").install "scripts/juhradial-mx.sh"
    (app/"homebrew").mkpath
    # A support edit without updating this formula fails rather than silently
    # changing an existing version's installed payload.
    SUPPORT_SHA256.each do |relative, digest|
      source = tap.path/relative
      odie "Support checksum mismatch: #{relative}" if Digest::SHA256.file(source).hexdigest != digest
      cp source, app/"homebrew"/source.basename
    end

    # Internal UI launches need the formula's interpreter, not the host Python.
    inreplace app/"overlay_actions.py" do |s|
      s.sub! "import os\n", "import os\nimport sys\n"
      s.gsub! '["python3",', "[sys.executable,"
      s.sub! '"python3 " + os.path.join', 'sys.executable + " " + os.path.join'
    end
    %w[settings_page_settings.py settings_page_flow.py].each do |file|
      inreplace app/file do |s|
        s.sub! "import json\n", "import json\nimport sys\n"
        s.gsub! '["python3",', "[sys.executable,"
      end
    end
    # Installing a package must not opt its user into login startup.
    inreplace app/"settings_config.py", '"start_at_login": True', '"start_at_login": False'
    inreplace app/"settings-qt/bridge/backend.py", '"start_at_login": True', '"start_at_login": False'

    common = <<~SH
      export PYTHONNOUSERSITE=1
      unset PYTHONHOME PYTHONPATH QT_PLUGIN_PATH QML2_IMPORT_PATH GI_TYPELIB_PATH
      export PATH="#{opt_bin}:#{HOMEBREW_PREFIX}/bin:$PATH"
      export YDOTOOL_SOCKET="${YDOTOOL_SOCKET:-${XDG_RUNTIME_DIR}/juhradial-homebrew/input.sock}"
    SH
    python = "#{libexec}/bin/python3.15 -s"
    helper = formula_opt_bin("zany130/juhradial-dev/ydotool")/"ydotoold"
    commands = {
      "juhradial-mx"       => "/bin/sh #{app}/homebrew/overlay.sh #{libexec}/bin/python3.15 #{app}",
      "juhradial-settings" => "/bin/sh #{app}/homebrew/settings.sh #{libexec}/bin/python3.15 #{app}",
      "juhradial-desktop"  => "#{python} #{app}/homebrew/desktop.py #{opt_share}",
      "juhradial-python"   => python,
      "juhradiald"         => "#{python} #{app}/homebrew/daemon-session.py #{libexec}/bin/juhradiald-real #{helper}",
    }
    commands.each do |name, command|
      (bin/name).write <<~SH
        #!/bin/sh
        #{common}
        exec #{command} "$@"
      SH
      chmod 0755, bin/name
    end

    (share/"applications").install "packaging/juhradial-mx.desktop", "packaging/org.kde.juhradialmx.settings.desktop"
    inreplace share/"applications/juhradial-mx.desktop", "Exec=juhradial-mx", "Exec=#{opt_bin}/juhradial-mx"
    inreplace share/"applications/org.kde.juhradialmx.settings.desktop", "Exec=juhradial-settings",
"Exec=#{opt_bin}/juhradial-settings"
    (share/"applications/juhradial-mx.desktop").append_lines "NoDisplay=true"
    (share/"icons/hicolor/scalable/apps").mkpath
    cp app/"assets/juhradial-mx.svg", share/"icons/hicolor/scalable/apps"
    (share/"applications").glob("*.desktop").each do |desktop|
      inreplace desktop, "Icon=juhradial-mx", "Icon=#{opt_share}/icons/hicolor/scalable/apps/juhradial-mx.svg"
      inreplace desktop, "Name=JuhRadial MX", "Name=JuhRadial MX (Homebrew)"
    end
    (share/"metainfo").install "packaging/org.juhlabs.JuhRadialMX.metainfo.xml"
    # Reference-only host rules. brew install must never copy these into /etc.
    (pkgshare/"udev").install "packaging/udev/70-juhradialmx-uaccess.rules", "packaging/udev/60-ydotool-uinput.rules"
    unit = buildpath/"packaging/systemd/juhradialmx-daemon.service"
    inreplace unit, "/usr/local/bin/juhradiald", (opt_bin/"juhradiald").to_s
    prefix.install unit
  end

  service do
    name linux: "juhradialmx-daemon"
  end

  def caveats
    <<~EOS
      This is a Linux desktop application. Do not start another installation concurrently.
      Use `brew services start zany130/juhradial-dev/juhradial-mx` for the daemon.
      Launch `juhradial-mx` for the overlay and `juhradial-settings` for settings.
      Login overlay startup is opt-in in Settings. Services do not install udev rules.
      Desktop files and reference udev rules are under #{share}.
      See packaging/homebrew/README.md in the development tap for desktop registration,
      device access, upgrades and removal. Never run brew services with sudo.
    EOS
  end

  test do
    ENV.delete "DISPLAY"
    ENV.delete "WAYLAND_DISPLAY"
    assert_match "0.4.5-beta.7", shell_output("#{bin}/juhradiald --version")
    output = shell_output("#{bin}/juhradial-python #{libexec}/share/juhradial/homebrew/check-runtime.py")
    assert_match "PyQt6.QtQml", output
    assert_match libexec.to_s, output
    # Formula tests must not write bytecode into the installed keg.
    system bin/"juhradial-python", "-X", "pycache_prefix=#{testpath}/pycache",
           "-m", "compileall", "-q", libexec/"share/juhradial"
  end
end

__END__
diff --git a/daemon/src/profiles.rs b/daemon/src/profiles.rs
index 687efca..df45bd8 100644
--- a/daemon/src/profiles.rs
+++ b/daemon/src/profiles.rs
@@ -269 +269,2 @@ pub mod direction {
-/// Respects XDG_CONFIG_HOME if set, otherwise uses ~/.config/
+/// Uses the same absolute-XDG validation as config.json. Empty or relative
+/// XDG_CONFIG_HOME values fall back to ~/.config/.
@@ -271,12 +272,2 @@ pub fn get_config_dir() -> PathBuf {
-    // Check XDG_CONFIG_HOME first (Task 2.3)
-    if let Ok(xdg_config) = std::env::var("XDG_CONFIG_HOME") {
-        return PathBuf::from(xdg_config).join(CONFIG_DIR_NAME);
-    }
-
-    // Fall back to ~/.config/
-    if let Some(home) = std::env::var_os("HOME") {
-        return PathBuf::from(home).join(".config").join(CONFIG_DIR_NAME);
-    }
-
-    // Last resort fallback
-    PathBuf::from(".config").join(CONFIG_DIR_NAME)
+    crate::config::Config::default_config_dir()
+        .unwrap_or_else(|| PathBuf::from(".config").join(CONFIG_DIR_NAME))
diff --git a/daemon/tests/xdg_paths.rs b/daemon/tests/xdg_paths.rs
new file mode 100644
index 0000000..f0472ce
--- /dev/null
+++ b/daemon/tests/xdg_paths.rs
@@ -0,0 +1,50 @@
+//! Test environment-dependent paths in child processes, never the desktop HOME.
+use std::path::PathBuf;
+use std::process::Command;
+
+#[test]
+fn xdg_paths_probe() {
+    let Some(expected) = std::env::var_os("JUH_TEST_EXPECT_CONFIG") else {
+        return;
+    };
+    let expected = PathBuf::from(expected);
+    assert_eq!(juhradiald::profiles::get_config_dir(), expected);
+    assert_eq!(
+        juhradiald::config::Config::default_config_dir(),
+        Some(expected.clone())
+    );
+    assert_eq!(
+        juhradiald::profiles::get_profiles_path(),
+        expected.join("profiles.json")
+    );
+}
+
+#[test]
+fn config_and_profiles_agree_for_all_xdg_values() {
+    let home = tempfile::tempdir().unwrap();
+    let custom = home.path().join("custom config");
+    for value in [None, Some(""), Some("relative"), custom.to_str()] {
+        let expected = match value {
+            Some(path) if std::path::Path::new(path).is_absolute() => PathBuf::from(path),
+            _ => home.path().join(".config"),
+        }
+        .join("juhradial");
+        let mut child = Command::new(std::env::current_exe().unwrap());
+        child
+            .args(["--exact", "xdg_paths_probe", "--nocapture"])
+            .env("HOME", home.path())
+            .env("JUH_TEST_EXPECT_CONFIG", expected)
+            .env_remove("XDG_CONFIG_HOME");
+        if let Some(value) = value {
+            child.env("XDG_CONFIG_HOME", value);
+        }
+        let output = child.output().unwrap();
+        assert!(
+            output.status.success(),
+            "XDG_CONFIG_HOME={value:?}: {} {}",
+            String::from_utf8_lossy(&output.stdout),
+            String::from_utf8_lossy(&output.stderr)
+        );
+    }
+    assert_eq!(std::fs::read_dir(home.path()).unwrap().count(), 0);
+}
