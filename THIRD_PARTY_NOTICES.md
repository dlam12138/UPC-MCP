# Third-party notices

## Protocol reference

The campus-card balance, free-classroom, Tangdaowan remaining-electricity and
library-seat protocol behavior was cross-checked against a historical MIT-licensed
version of the UPCpocket Android project. Its original license follows:

MIT License

Copyright (c) 2026 3beuml

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.

Public website paths, public frontend configuration and request signatures are
protocol implementation details. They are not a user's password or login token;
authenticated tools still require the user's own locally configured account.

## Fonts

The local settings page bundles subsets of **Noto Sans SC** and **Noto Serif SC**,
distributed under the SIL Open Font License 1.1. Their complete license notices
are included alongside the fonts:

- `src/upc_mcp/settings_assets/notosanssc-OFL.txt`
- `src/upc_mcp/settings_assets/notoserifsc-OFL.txt`

Upstream: [Noto Sans SC](https://github.com/google/fonts/tree/main/ofl/notosanssc)
and [Noto Serif SC](https://github.com/google/fonts/tree/main/ofl/notoserifsc).

## Runtime dependencies

Dependencies such as MCP, HTTPX, Pydantic, cryptography, websockets and pywin32
remain under their respective upstream licenses. They are installed separately;
the release does not bundle a Python interpreter or third-party executables.
