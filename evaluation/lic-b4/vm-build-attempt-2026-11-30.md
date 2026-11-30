# lic build attempt on Cloud Agent VM (2026-11-30)

- Repo: `https://github.com/li-langverse/lic` at `f577dd4200301122ad177c7521664c6286c63280` (not built here).
- VM toolchain: Ubuntu clang 18.1.3; lic upstream docs require LLVM 22 for a full build.
- No `lic` binary was produced on this host; **no local reproduction log** for `grant_inline_{ok,fail}.li`.
- Maintainer matrices are in `corrected_matrix.txt` and `main_matrix.txt` (lic @ f577dd42, default `lic build <f> -o <out>`).