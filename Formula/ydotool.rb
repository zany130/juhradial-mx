class Ydotool < Formula
  desc "Generic Linux command-line input tool"
  homepage "https://github.com/ReimuNotMoe/ydotool"
  url "https://github.com/ReimuNotMoe/ydotool/archive/refs/tags/v1.0.4.tar.gz"
  sha256 "ba075a43aa6ead51940e892ecffa4d0b8b40c241e4e2bc4bd9bd26b61fde23bd"
  license "AGPL-3.0-only"

  depends_on "cmake" => :build
  depends_on "pkgconf" => :build
  depends_on "scdoc" => :build
  depends_on :linux

  def install
    inreplace "CMakeLists.txt", "add_subdirectory(Daemon)", "" # Application owns the helper lifecycle.
    system "cmake", "-S", ".", "-B", "build", "-DCMAKE_POLICY_VERSION_MINIMUM=3.5", *std_cmake_args
    system "cmake", "--build", "build"
    system "cmake", "--install", "build"
  end

  test do
    assert_match "Usage", shell_output("#{bin}/ydotool --help 2>&1")
  end
end
