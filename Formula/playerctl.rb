class Playerctl < Formula
  desc "Control media players through the MPRIS D-Bus interface"
  homepage "https://github.com/altdesktop/playerctl"
  url "https://github.com/altdesktop/playerctl/archive/refs/tags/v2.4.1.tar.gz"
  sha256 "75957ad5071956f563542c7557af16a57e40b4a7f66bc9b6373d022ec5eef548"
  license "LGPL-3.0-or-later"

  depends_on "meson" => :build
  depends_on "ninja" => :build
  depends_on "pkgconf" => :build
  depends_on "glib"
  depends_on :linux

  def install
    system "meson", "setup", "build", "-Dgtk-doc=false", "-Dintrospection=false", *std_meson_args
    system "meson", "compile", "-C", "build"
    system "meson", "install", "-C", "build"
  end

  test do
    assert_match version.to_s, shell_output("#{bin}/playerctl --version")
  end
end
