# Dependency review

The application talks directly to USB HID. No VKB-Link binary, vendor configuration utility or user profile is required or shipped.

| Direct package | Build reviewed | Terms used |
| --- | --- | --- |
| grpcio | 1.86.1 | Apache-2.0 |
| protobuf | 7.37.1 | BSD-3-Clause |
| hidapi | 0.16.0 | BSD option for cython-hidapi and HIDAPI |
| Pillow | 13.0.0 | MIT-CMU with additional bundled library notices |
| pywebview | 6.2.1 | BSD-3-Clause |

The build collects license files from installed distributions, Python and this directory into a readable notice embedded in the executable. Run `StarSeatLink.exe --licenses` to read it. PyInstaller's [bootloader exception](https://pyinstaller.org/en/stable/license.html) applies to the unmodified packager used here.

## Supplementary notices

- The [proxy_tools source](https://github.com/jtushman/proxy_tools/blob/master/LICENSE.txt) gives BSD terms despite the wheel metadata saying MIT. The BSD notice is retained.
- [HIDAPI](https://github.com/libusb/hidapi/blob/hidapi-0.16.0/LICENSE-bsd.txt) is the native library used by the Python wrapper.
- The bundled Microsoft loader and managed WebView2 DLLs matched [SDK 1.0.3856.49](https://www.nuget.org/packages/Microsoft.Web.WebView2/1.0.3856.49) in the reviewed Windows build. Both SDK notices are included. Users supply the WebView2 Runtime.
- Other upstream notices come from [gRPC](https://github.com/grpc/grpc/blob/v1.86.1/NOTICE.txt), [Expat](https://github.com/libexpat/libexpat/blob/R_2_8_1/expat/COPYING), [OpenSSL](https://github.com/openssl/openssl/blob/openssl-3.0.21/LICENSE.txt) and [zlib](https://github.com/madler/zlib/blob/develop/LICENSE).

## Release checks

This inventory covers the direct requirements and available distribution notices. Review changes to native libraries, statically linked components, Windows runtime redistribution terms and third-party code on each release. In particular, do not infer that a package's top-level license covers every embedded component. Check the generated notices against the exact shipped artifact. No third-party software is relicensed under this project's MIT license.
