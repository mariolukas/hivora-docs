/**
 * Render one page of a PDF exported from the Hivora Cloud (e.g. the bait
 * station labels) into a handbook image.
 *
 *   pdfPageToWebp(pdf, name, { lang, dpi, crop?, border? })
 *     -> docs/_assets/cloud/<lang>/<name>.webp
 *
 * Rasterising uses Ghostscript (`gs`, e.g. `brew install ghostscript` or the
 * distro package); Chromium cannot render PDFs headless. The PDF must come from
 * the local dev stack (the flows download it through the UI).
 */
import { execFileSync } from 'node:child_process'
import { mkdirSync, mkdtempSync, readFileSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import path from 'node:path'
import sharp from 'sharp'

import { assetRoot, type DocsLang } from './capture'
import { guardHasPassed } from './guard'

export interface PdfShotOptions {
    lang: DocsLang
    /** Raster resolution (default 300). */
    dpi?: number
    /** 1-based page number (default 1). */
    page?: number
    /** Keep only this region of the rendered page, in millimetres from the top left. */
    cropMm?: { left: number; top: number; width: number; height: number }
    /** Output width in px (keeps the aspect ratio). */
    width?: number
    /** Draw a thin grey frame so a white label stands out on a white page. */
    frame?: boolean
}

const NAME_RE = /^[a-z0-9][a-z0-9-]*$/

export function rasterizePdfPage(pdfPath: string, dpi: number, page: number): Buffer {
    const dir = mkdtempSync(path.join(tmpdir(), 'hivora-pdf-'))
    const out = path.join(dir, 'page.png')
    try {
        execFileSync(
            'gs',
            [
                '-dSAFER',
                '-dBATCH',
                '-dNOPAUSE',
                '-dQUIET',
                '-sDEVICE=png16m',
                '-dTextAlphaBits=4',
                '-dGraphicsAlphaBits=4',
                `-r${dpi}`,
                `-dFirstPage=${page}`,
                `-dLastPage=${page}`,
                `-sOutputFile=${out}`,
                pdfPath,
            ],
            { stdio: ['ignore', 'ignore', 'pipe'] },
        )
        return readFileSync(out)
    } catch (err) {
        if ((err as NodeJS.ErrnoException).code === 'ENOENT') {
            throw new Error('Ghostscript (gs) is required to render PDF pages for the handbook.')
        }
        throw err
    } finally {
        rmSync(dir, { recursive: true, force: true })
    }
}

export async function pdfPageToWebp(pdfPath: string, name: string, opts: PdfShotOptions): Promise<string> {
    if (!guardHasPassed()) {
        throw new Error('pdfPageToWebp() called before assertDocsEnvironment() passed. Refusing to render.')
    }
    if (!NAME_RE.test(name)) throw new Error(`Invalid image name "${name}" (use lowercase kebab-case).`)
    const dpi = opts.dpi ?? 300
    let img = sharp(rasterizePdfPage(pdfPath, dpi, opts.page ?? 1))
    if (opts.cropMm) {
        const px = (mm: number) => Math.round((mm / 25.4) * dpi)
        img = sharp(
            await img
                .extract({
                    left: px(opts.cropMm.left),
                    top: px(opts.cropMm.top),
                    width: px(opts.cropMm.width),
                    height: px(opts.cropMm.height),
                })
                .png()
                .toBuffer(),
        )
    }
    if (opts.width) img = sharp(await img.resize({ width: opts.width }).png().toBuffer())
    if (opts.frame) {
        img = sharp(
            await img
                .extend({ top: 2, bottom: 2, left: 2, right: 2, background: '#c8c8c8' })
                .png()
                .toBuffer(),
        )
    }
    const dir = path.join(assetRoot(), opts.lang)
    mkdirSync(dir, { recursive: true })
    const file = path.join(dir, `${name}.webp`)
    await img.webp({ quality: 90 }).toFile(file)
    return file
}
