// @vitest-environment node

import { describe, expect, it } from 'vitest'

import {
  deliverableBlob,
  deliverableContentType,
  deliverableFileName,
  DELIVERABLE_KINDS,
} from './deliveryCenterClient'
import type { DeliverableFileWire } from '../api/generated'

/**
 * The delivery centre's download names, watched.
 *
 * **The defect the names must hold against.** The service binds the two
 * drafts of one binding under the same tail — the publication's own
 * receipt name — so a name that is only the path's tail is one name for
 * two of the four files, and the browser keeps them apart by renaming the
 * second. The measured 2026-12-09 export carried it: two of the four
 * downloads were `published.bin`. The four download names must therefore
 * be four, and they must say what each file is. The witness here goes
 * red when the naming reverts to the tail: test four re-spells the old
 * rule and shows it collides on the same export.
 *
 * The four shapes are the service's own, from the export wire: two drafts
 * sharing one tail, and two rendered documents with their own tails.
 */

function deliverableWire(
  kind: string,
  relativePath: string,
  filename = '',
  contentType = '',
): DeliverableFileWire {
  return {
    kind,
    relative_path: relativePath,
    content_base64: '',
    sha256: '0'.repeat(64),
    size_bytes: 0,
    filename,
    content_type: contentType,
  }
}

/** The export's four shapes, as the service names them. */
const SERVICE_EXPORT: DeliverableFileWire[] = [
  deliverableWire(
    'marked',
    'deliverables/0e1f2a3b/published.bin',
    'marked-pv-01a2d02b-4ccd-76.docx',
    'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
  ),
  deliverableWire(
    'clean',
    'deliverables/4c5d6e7f/published.bin',
    'clean-pv-01a2d02b-4ccd-76.docx',
    'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
  ),
  deliverableWire(
    'response_table',
    'deliverables/9a8b7c6d/response-table.md',
    'response_table-pv-01a2d02b-4ccd-76.md',
    'text/markdown; charset=utf-8',
  ),
  deliverableWire(
    'quality_report',
    'deliverables/9a8b7c6d/quality-report.md',
    'quality_report-pv-01a2d02b-4ccd-76.md',
    'text/markdown; charset=utf-8',
  ),
]

describe('the download names of the delivery centre', () => {
  it('names the four deliverables of one export four times, and distinct', () => {
    const names = SERVICE_EXPORT.map((d) => deliverableFileName(d))

    // Four, non-empty, and no name carried by more than one of the four.
    expect(names).toHaveLength(4)
    for (const name of names) {
      expect(name.length).toBeGreaterThan(0)
      expect(names.filter((n) => n === name)).toHaveLength(1)
    }

    // The two same-tailed drafts land on distinct DOCX names and the two
    // rendered documents on Markdown names, each carrying the round's id.
    expect(names).toEqual([
      'marked-pv-01a2d02b-4ccd-76.docx',
      'clean-pv-01a2d02b-4ccd-76.docx',
      'response_table-pv-01a2d02b-4ccd-76.md',
      'quality_report-pv-01a2d02b-4ccd-76.md',
    ])
  })

  it('names every kind of the contract, in order', () => {
    // Without a service filename, each kind derives its own correct
    // extension from the kind rather than trusting a receipt tail such as
    // published.bin.
    const names = DELIVERABLE_KINDS.map((kind) =>
      deliverableFileName(deliverableWire(kind, `deliverables/${kind}-file.bin`)),
    )
    expect(names).toEqual(['marked.docx', 'clean.docx', 'response_table.md', 'quality_report.md'])
  })

  it('keeps a tail with no extension out of the name', () => {
    expect(deliverableFileName(deliverableWire('marked', 'deliverables/archive'))).toBe(
      'marked.docx',
    )
    // A tail that starts with a dot is a mark, not an extension.
    expect(deliverableFileName(deliverableWire('marked', 'deliverables/.keep'))).toBe('marked.docx')
    // An unknown kind with no tail still keeps its own name.
    expect(deliverableFileName(deliverableWire('custom', 'deliverables/'))).toBe('custom')
  })

  it('serves every kind with its own media type', () => {
    expect(SERVICE_EXPORT.map((d) => deliverableContentType(d))).toEqual([
      'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
      'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
      'text/markdown; charset=utf-8',
      'text/markdown; charset=utf-8',
    ])
    const blobs = SERVICE_EXPORT.map((d) =>
      deliverableBlob({ ...d, content_base64: btoa('bytes') }),
    )
    expect(blobs.map((blob) => blob.type)).toEqual([
      'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
      'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
      'text/markdown; charset=utf-8',
      'text/markdown; charset=utf-8',
    ])
  })

  it('shows the tail-alone naming colliding on the same export', () => {
    // The old rule, re-spelled: the tail alone. Under it, two of the four
    // names collide, which is the defect itself — so the distinctness
    // check this file carries is one the old rule would not pass.
    const oldNames = SERVICE_EXPORT.map((d) => d.relative_path.split(/[\\/]/).pop() ?? d.kind)
    const collisions = oldNames.filter((n, i) => oldNames.indexOf(n) !== i)
    expect(collisions.length).toBeGreaterThan(0)
  })
})
