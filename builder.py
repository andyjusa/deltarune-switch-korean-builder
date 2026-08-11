#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import shutil
import stat
import subprocess
import sys
import tempfile
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


TITLE_ID = "0100A0D022A68000"
PATCH_VERSION = "2.1.6"
UTMT_VERSION = "0.9.1.2"
ASSET_REVISION = "4d4628eb89b888bd0df0614c3e49d91e87eba6fe"


@dataclass(frozen=True)
class Download:
    filename: str
    url: str
    sha256: str


MANUAL_PATCH = Download(
    "manualpatchwindows2.1.6.zip",
    "https://github.com/newhajinyoon/deltarunekr/releases/download/2.1/manualpatchwindows2.1.6.zip",
    "dd7621f062e8a030ecacb45452e6668de37a395185a9897ff17eb606dc531234",
)
IMPORT_ASSETS = Download(
    "import-assets.zip",
    "https://raw.githubusercontent.com/newhajinyoon/deltarunekr/"
    f"{ASSET_REVISION}/assetview/assets/"
    "%EC%9E%84%ED%8F%AC%ED%8A%B8%20%EC%97%90%EC%85%8B%EB%93%A4.zip",
    "5f4a09e2f9f733718ce613dbb8cb4b747d1a50590810baaf4fb7527dbe4fb912",
)
UTMT_DOWNLOADS = {
    "Darwin": Download(
        f"UTMT_CLI_v{UTMT_VERSION}-macOS.zip",
        f"https://github.com/UnderminersTeam/UndertaleModTool/releases/download/{UTMT_VERSION}/"
        f"UTMT_CLI_v{UTMT_VERSION}-macOS.zip",
        "807ec42dea3e652a9f2547f2f4c45c6e5b3f82282c99ed1ac4bf387e733540cd",
    ),
    "Linux": Download(
        f"UTMT_CLI_v{UTMT_VERSION}-Ubuntu.zip",
        f"https://github.com/UnderminersTeam/UndertaleModTool/releases/download/{UTMT_VERSION}/"
        f"UTMT_CLI_v{UTMT_VERSION}-Ubuntu.zip",
        "dabc8c16f49c06dc523de74c68c69c83012da6bf0a14c3205876bf65d1fa7300",
    ),
}

EXPECTED_GAME_FILES = {
    "game.win": "ecb9dab7a8e2e0277bb87c1bd37f8c0e2fc8545d627b548f904009da3f434b2e",
    "chapter1_switch/game.win": "38a88c79837e4d3153dea834f0306db59e090c94177d7456abd82377840055e4",
    "chapter2_switch/game.win": "44a4fda8f19043806519d53a4c19edbf6dd63b2276c007a558357de03503a4a5",
    "chapter3_switch/game.win": "ef5c1d0a1737d9e231ed9f85c6c790e43b5bc3b0c29e685d1c580fced5093e39",
    "chapter4_switch/game.win": "c8c868702a75a19a2e226146d6ecc045be15fed3a259f0ef27c239ce08a67965",
    "chapter5_switch/game.win": "0b3e4a922036a76ea5a1cf41126177a11a7e5bf3edd3aaa327e526226953efbe",
}

IMPORT_GML = "Scripts/Resource Importers/ImportGML.csx"
IMPORT_FONTS = "Scripts/Resource Importers/ImportFonts.csx"
IMPORT_GRAPHICS = "Scripts/Resource Importers/ImportGraphics.csx"
IMPORT_SOUNDS = "Scripts/Resource Importers/ImportSounds.csx"

LAUNCHER_CODES = (
    "gml_GlobalScript_scr_init",
    "gml_Object_obj_ui_chapter_Create_0",
    "gml_Object_obj_screen_select_footer_Create_0",
    "gml_Object_obj_screen_loading_Create_0",
    "gml_Object_obj_CHAPTER_SELECT_Create_0",
    "gml_Object_obj_init_console_Create_0",
    "gml_Object_obj_init_pc_Create_0",
)

LAUNCHER_REPLACEMENTS = {
    '"The Beginning" : "はじまり"': '"The Beginning" : "시작"',
    '"A Cyber\'s World" : "サイバーワールド"': '"A Cyber\'s World" : "사이버의 세계"',
    '"Late Night" : "レイトナイト"': '"Late Night" : "심야방송"',
    '"Prophecy" : "予言"': '"Prophecy" : "예언"',
    '"Festival Day" : "お祭り"': '"Festival Day" : "축제 날"',
    '"日本語" : "English"': '"한국어" : "English"',
    '"Quit" : "終了"': '"Quit" : "종료"',
    '"Play" : "プレイする"': '"Play" : "플레이"',
    '"Do Not" : "もどる"': '"Do Not" : "취소"',
    '"CHAPTER " + string(arg0) + "を\\nはじめます"': '"CHAPTER " + string(arg0) + "을\\n시작합니다"',
    '"チャプター\\n選択画面\\nよみこみ中"': '"챕터\\n선택을\\n불러오는 중"',
    '"Would you like to start from Chapter 1?" : "Chapter 1から始めますか？"':
        '"Would you like to start from Chapter 1?" : "챕터 1부터 시작합니까?"',
    '"Yes" : "はい"': '"Yes" : "네"',
    '"No" : "いいえ"': '"No" : "아니오"',
    '"Chapter " + string(_chapter_in_progress) + "から続けますか？"':
        '"챕터 " + string(_chapter_in_progress) + "부터 시작합니까?"',
    '"Chapter " + string(_chapter_completed) + "はクリア済みです。"':
        '"챕터 " + string(_chapter_completed) + "가 클리어되어 있습니다."',
    '"Chapter " + string(_chapter_completed + 1) + "をプレイ"':
        '"챕터 " + string(_chapter_completed + 1) + " 플레이"',
    '"Chapter Select" : "チャプター選択"': '"Chapter Select" : "챕터 선택"',
    '"Do Not Import" : "取り込まない"': '"Do Not Import" : "불러오지 않기"',
    '"Proceed without importing?" : "取り込まずに進めますか？"':
        '"Proceed without importing?" : "불러오지 않고 계속합니까?"',
}

SWITCH_LANGUAGE_OLD = "_lang = substr(switch_language_get_desired_language(), 1, 2);"
SWITCH_LANGUAGE_NEW = (
    '_lang = (substr(switch_language_get_desired_language(), 1, 2) != "ko") ? "en" : "ja";'
)
PC_LANGUAGE_OLD = '_lang = (substr(_locale, 1, 2) != "ja") ? "en" : "ja";'
PC_LANGUAGE_NEW = '_lang = (substr(_locale, 1, 2) != "ko") ? "en" : "ja";'


class BuildError(RuntimeError):
    pass


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for block in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def download_file(spec: Download, downloads: Path) -> Path:
    downloads.mkdir(parents=True, exist_ok=True)
    destination = downloads / spec.filename
    if destination.exists() and sha256(destination) == spec.sha256:
        print(f"[cache] {spec.filename}")
        return destination
    if destination.exists():
        destination.unlink()
    temporary = destination.with_suffix(destination.suffix + ".part")
    print(f"[download] {spec.url}")
    request = urllib.request.Request(spec.url, headers={"User-Agent": "drk-switch-builder/0.1"})
    try:
        with urllib.request.urlopen(request) as response, temporary.open("wb") as output:
            shutil.copyfileobj(response, output)
    except Exception:
        temporary.unlink(missing_ok=True)
        raise
    actual = sha256(temporary)
    if actual != spec.sha256:
        temporary.unlink(missing_ok=True)
        raise BuildError(f"checksum mismatch for {spec.filename}: {actual}")
    temporary.replace(destination)
    return destination


def safe_extract(archive: Path, destination: Path) -> None:
    marker = destination / ".ready"
    if marker.exists() and marker.read_text(encoding="utf-8").strip() == sha256(archive):
        return
    if destination.exists():
        shutil.rmtree(destination)
    destination.mkdir(parents=True)
    root = destination.resolve()
    with ZipFile(archive) as zip_file:
        for member in zip_file.infolist():
            target = (destination / member.filename).resolve()
            if root not in target.parents and target != root:
                raise BuildError(f"unsafe ZIP member: {member.filename}")
        zip_file.extractall(destination)
    marker.write_text(sha256(archive) + "\n", encoding="utf-8")


def prepare_dependencies(cache: Path) -> tuple[Path, Path, Path]:
    system = platform.system()
    if system not in UTMT_DOWNLOADS:
        raise BuildError("Only macOS and x86_64 Linux hosts are currently supported")
    downloads = cache / "downloads"
    manual_zip = download_file(MANUAL_PATCH, downloads)
    assets_zip = download_file(IMPORT_ASSETS, downloads)
    utmt_zip = download_file(UTMT_DOWNLOADS[system], downloads)
    manual = cache / "manual-patch"
    assets = cache / "import-assets"
    utmt = cache / "utmt"
    safe_extract(manual_zip, manual)
    safe_extract(assets_zip, assets)
    safe_extract(utmt_zip, utmt)
    executable = utmt / "UndertaleModCli"
    if not executable.exists():
        executable = utmt / "UndertaleModCli.exe"
    if not executable.exists():
        raise BuildError("UndertaleModCli was not found in the official archive")
    executable.chmod(executable.stat().st_mode | stat.S_IXUSR)
    return manual, assets, executable


def validate_romfs(romfs: Path, allow_unknown: bool) -> None:
    if not romfs.is_dir():
        raise BuildError(f"RomFS directory does not exist: {romfs}")
    mismatches = []
    for relative, expected in EXPECTED_GAME_FILES.items():
        path = romfs / relative
        if not path.is_file():
            raise BuildError(f"missing Switch game data: {relative}")
        actual = sha256(path)
        if actual != expected:
            mismatches.append((relative, actual))
    if mismatches and not allow_unknown:
        details = "\n".join(f"  {path}: {digest}" for path, digest in mismatches)
        raise BuildError(
            "The input is not the supported US Switch v1.09 RomFS. "
            "Use --allow-unknown-version only for an experimental attempt.\n" + details
        )
    if mismatches:
        print("[warning] unknown game.win hashes; continuing experimentally")


def run(command: list[str], *, answers: str | None = None, capture: bool = False) -> str:
    print("[run] " + " ".join(command))
    executable = Path(command[0])
    working_directory = executable.parent if executable.name.startswith("UndertaleModCli") else None
    result = subprocess.run(
        command,
        input=answers,
        text=True,
        stdout=subprocess.PIPE if capture else None,
        stderr=subprocess.STDOUT if capture else None,
        cwd=working_directory,
        check=False,
    )
    if result.returncode != 0:
        output = result.stdout or ""
        raise BuildError(f"command failed ({result.returncode}): {' '.join(command)}\n{output[-4000:]}")
    return result.stdout or ""


def utmt_script(utmt: Path, source: Path, script: Path, output: Path, answers: str) -> None:
    run([str(utmt), "load", str(source), "-s", str(script), "-o", str(output)], answers=answers)


def patch_launcher_code(code_dir: Path) -> None:
    replacement_hits = 0
    for file in code_dir.glob("*.gml"):
        text = file.read_text(encoding="utf-8-sig")
        for old, new in LAUNCHER_REPLACEMENTS.items():
            count = text.count(old)
            if count:
                text = text.replace(old, new)
                replacement_hits += count
        switch_count = text.count(SWITCH_LANGUAGE_OLD)
        pc_count = text.count(PC_LANGUAGE_OLD)
        text = text.replace(SWITCH_LANGUAGE_OLD, SWITCH_LANGUAGE_NEW)
        text = text.replace(PC_LANGUAGE_OLD, PC_LANGUAGE_NEW)
        replacement_hits += switch_count + pc_count
        file.write_text(text, encoding="utf-8", newline="\n")
    if replacement_hits < 20:
        raise BuildError(f"launcher adapter matched too few expressions: {replacement_hits}")


def patch_chapter_scripts(source: Path, destination: Path) -> None:
    shutil.copytree(source, destination)
    localization = destination / "gml_GlobalScript_scr_84_init_localization.gml"
    text = localization.read_text(encoding="utf-8-sig")
    hits = text.count(SWITCH_LANGUAGE_OLD)
    if hits == 0:
        raise BuildError(f"Switch language hook not found in {localization}")
    localization.write_text(text.replace(SWITCH_LANGUAGE_OLD, SWITCH_LANGUAGE_NEW), encoding="utf-8")


def stage_graphics(source: Path, destination: Path) -> None:
    sprites = destination / "Sprites"
    sprites.mkdir(parents=True)
    copied: dict[str, Path] = {}
    for image in sorted(source.rglob("*.png")):
        target = sprites / image.name
        previous = copied.get(image.name)
        if previous is not None and sha256(previous) != sha256(image):
            raise BuildError(f"conflicting sprite filename: {image.name}")
        shutil.copy2(image, target)
        copied[image.name] = target
    if not copied:
        raise BuildError(f"no sprite assets found in {source}")


def stage_launcher_fonts(assets: Path, destination: Path) -> None:
    destination.mkdir(parents=True)
    source = assets / "폰트들" / "챕터 1"
    for name in ("fnt_ja_main", "fnt_ja_mainbig", "fnt_ja_small", "fnt_ja_dotumche", "fnt_ja_comicsans"):
        for filename in (f"{name}.png", f"glyphs_{name}.csv"):
            shutil.copy2(source / filename, destination / filename)


def dump_launcher_code(utmt: Path, source: Path, destination: Path) -> Path:
    destination.mkdir(parents=True)
    for name in LAUNCHER_CODES:
        run([str(utmt), "dump", str(source), "-c", name, "-o", str(destination)], capture=True)
    code_dir = destination / "CodeEntries"
    if len(list(code_dir.glob("*.gml"))) != len(LAUNCHER_CODES):
        raise BuildError("failed to dump every required launcher code entry")
    patch_launcher_code(code_dir)
    return code_dir


def verify_game_file(utmt: Path, path: Path) -> None:
    info = run([str(utmt), "info", str(path)], capture=True)
    if "Quick Information:" not in info or "Is GMS2 - True" not in info:
        raise BuildError(f"UTMT did not recognize the generated file: {path}")


def build_launcher(utmt: Path, romfs: Path, assets: Path, work: Path, output_romfs: Path) -> None:
    launcher = work / "launcher"
    code = dump_launcher_code(utmt, romfs / "game.win", launcher / "dump")
    fonts = launcher / "fonts"
    stage_launcher_fonts(assets, fonts)
    code_win = launcher / "game-code.win"
    final = output_romfs / "game.win"
    utmt_script(utmt, romfs / "game.win", utmt.parent / IMPORT_GML, code_win, f"{code}\nY\n")
    utmt_script(utmt, code_win, utmt.parent / IMPORT_FONTS, final, f"{fonts}\n")
    verify_game_file(utmt, final)


def build_chapter(
    chapter: int, utmt: Path, romfs: Path, manual: Path, assets: Path, work: Path, output_romfs: Path
) -> None:
    label = f"chapter{chapter}"
    chapter_work = work / label
    scripts = chapter_work / "scripts"
    graphics = chapter_work / "graphics"
    patch_chapter_scripts(assets / "스크립트들" / f"챕터 {chapter}", scripts)
    stage_graphics(assets / "스프라이트들" / f"챕터 {chapter}", graphics)
    original = romfs / f"{label}_switch" / "game.win"
    code_win = chapter_work / "game-code.win"
    font_win = chapter_work / "game-font.win"
    graphics_win = chapter_work / "game-graphics.win"
    destination = output_romfs / f"{label}_switch"
    destination.mkdir(parents=True)
    final = destination / "game.win"
    utmt_script(utmt, original, utmt.parent / IMPORT_GML, code_win, f"{scripts}\nY\n")
    fonts = assets / "폰트들" / f"챕터 {chapter}"
    utmt_script(utmt, code_win, utmt.parent / IMPORT_FONTS, font_win, f"{fonts}\n")
    utmt_script(utmt, font_win, utmt.parent / IMPORT_GRAPHICS, graphics_win, f"Y\n{graphics / 'Sprites'}\n")
    sounds = assets / "사운드들" / f"챕터 {chapter}"
    if sounds.is_dir():
        sound_answers = f"{sounds}\nY\nN\nY\nY\nN\nN\n"
        utmt_script(utmt, graphics_win, utmt.parent / IMPORT_SOUNDS, final, sound_answers)
    else:
        shutil.copy2(graphics_win, final)
    language_source = manual / "언어파일들" / f"{label}_windows" / "lang" / "lang_ja.json"
    language_destination = destination / "lang" / "lang_ja.json"
    language_destination.parent.mkdir(parents=True)
    shutil.copy2(language_source, language_destination)
    with language_destination.open(encoding="utf-8-sig") as file:
        parsed = json.load(file)
    if not isinstance(parsed, dict) or not parsed:
        raise BuildError(f"invalid language JSON for chapter {chapter}")
    if chapter == 3:
        video = "tennaIntroKRf1_compressed_28.mp4"
        video_destination = destination / "vid" / video
        video_destination.parent.mkdir(parents=True)
        shutil.copy2(manual / "언어파일들" / "chapter3_windows" / "vid" / video, video_destination)
    if chapter == 5:
        video = "ch5_intro_jp.mp4"
        video_destination = destination / "vid" / video
        video_destination.parent.mkdir(parents=True)
        shutil.copy2(manual / "언어파일들" / "chapter5_windows" / "vid" / video, video_destination)
    verify_game_file(utmt, final)


def write_metadata(package: Path) -> None:
    readme = "# DELTARUNE Switch 한국어 패치 (로컬 생성본)\n\n"
    readme += f"- 대상: US Switch v1.09 / Title ID `{TITLE_ID}`\n"
    readme += f"- 공개 한글패치: v{PATCH_VERSION}\n"
    readme += f"- UTMT: v{UTMT_VERSION}\n\n"
    readme += "`atmosphere` 폴더를 SD 카드 최상위에 병합하세요. 제거하려면 "
    readme += f"`/atmosphere/contents/{TITLE_ID}/` 폴더만 삭제하세요.\n\n"
    readme += "이 결과물은 사용자가 제공한 게임 데이터에서 로컬 생성되었습니다. "
    readme += "공개 재배포하지 마세요. 실기 전 구간 검증 전까지는 실험판입니다.\n"
    (package / "README-KO.md").write_text(readme, encoding="utf-8")
    checksums = []
    for file in sorted((package / "atmosphere").rglob("*")):
        if file.is_file():
            checksums.append(f"{sha256(file)}  {file.relative_to(package).as_posix()}")
    (package / "SHA256SUMS.txt").write_text("\n".join(checksums) + "\n", encoding="utf-8")


def make_zip(package: Path) -> Path:
    archive = package.with_suffix(".zip")
    if archive.exists():
        archive.unlink()
    with ZipFile(archive, "w", compression=ZIP_DEFLATED, compresslevel=9) as zip_file:
        for file in sorted(package.rglob("*")):
            if file.is_file():
                zip_file.write(file, (Path(package.name) / file.relative_to(package)).as_posix())
    with ZipFile(archive) as zip_file:
        bad = zip_file.testzip()
        if bad is not None:
            raise BuildError(f"ZIP verification failed at {bad}")
    return archive


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build a Korean LayeredFS package from a user-extracted DELTARUNE Switch v1.09 RomFS"
    )
    parser.add_argument("--romfs", type=Path, required=True, help="extracted merged v1.09 RomFS directory")
    parser.add_argument("--output", type=Path, default=Path("dist"), help="output parent directory")
    parser.add_argument("--cache", type=Path, default=Path(".cache"), help="download/tool cache")
    parser.add_argument("--allow-unknown-version", action="store_true")
    parser.add_argument("--no-zip", action="store_true")
    parser.add_argument("--force", action="store_true", help="replace only the builder's existing output package")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    repo = Path(__file__).resolve().parent
    romfs = args.romfs.expanduser().resolve()
    cache = (repo / args.cache).resolve() if not args.cache.is_absolute() else args.cache.resolve()
    output_parent = (repo / args.output).resolve() if not args.output.is_absolute() else args.output.resolve()
    package = output_parent / "deltarune-korean-switch-v109"
    try:
        validate_romfs(romfs, args.allow_unknown_version)
        manual, assets, utmt = prepare_dependencies(cache)
        if package.exists():
            if not args.force:
                raise BuildError(f"output already exists: {package} (use --force to replace it)")
            shutil.rmtree(package)
        package.mkdir(parents=True)
        output_romfs = package / "atmosphere" / "contents" / TITLE_ID / "romfs"
        output_romfs.mkdir(parents=True)
        work_parent = cache / "work"
        work_parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="build-", dir=work_parent) as temporary:
            work = Path(temporary)
            build_launcher(utmt, romfs, assets, work, output_romfs)
            for chapter in range(1, 6):
                build_chapter(chapter, utmt, romfs, manual, assets, work, output_romfs)
        write_metadata(package)
        forbidden = [
            path for path in package.rglob("*")
            if path.is_file() and path.suffix.lower() in {".nsp", ".nca", ".tik", ".keys"}
        ]
        if forbidden:
            raise BuildError("forbidden original/key files entered the output")
        print(f"[done] {package}")
        if not args.no_zip:
            archive = make_zip(package)
            print(f"[done] {archive} ({archive.stat().st_size} bytes)")
        print("[note] Static validation passed; real Switch testing is still required.")
        return 0
    except (BuildError, OSError, subprocess.SubprocessError, json.JSONDecodeError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
