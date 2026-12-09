/**
 * The account surfaces' words, read from the interface's one table.
 *
 * **Why the words are not in this folder.** The tree keeps every sentence a
 * reader is shown in `app/strings.ts`, where the Chinese-primary rule and the
 * Han accounting can see all of them at once. What lives here is the way the
 * accounts surfaces address that table: a typed key and a placeholder filler,
 * so that a number the service owns -- a minimum length, a cooldown, a code
 * lifetime, the days a session may last -- arrives as a parameter and is
 * never written into a sentence.
 *
 * **The keys are the approved design's own** (`docs/design/accounts-ui-2026-12-10.md`
 * section 13.2), and the sentences are the design prototype's, copied from
 * its `COPY` table without paraphrase.
 */

import { TEXT } from '../app/strings'

/** The product's own name. A proper noun, so it is not a sentence in the table. */
export const BRAND = 'LabCairn'

/** Every sentence the account surfaces say, by the design's key. */
export const COPY = TEXT.accounts

/** One key of the table. */
export type CopyKey = keyof typeof COPY

/**
 * The sentence for *key*, with its `{placeholders}` filled.
 *
 * A placeholder with no parameter is left as it is rather than replaced with
 * an empty string: a sentence that lost a word is a sentence nobody wrote,
 * and one that kept its placeholder is visibly unfinished.
 */
export function t(key: CopyKey, params: Readonly<Record<string, string | number>> = {}): string {
  return COPY[key].replace(/\{(\w+)\}/g, (whole: string, name: string) =>
    name in params ? String(params[name]) : whole,
  )
}

/**
 * The word for the channel a code went out by, and the service's masked
 * destination beside it.
 *
 * The design asks the service for the channel word; today's answer carries
 * the masked destination and no channel, so the word is read from the shape
 * of the service's own value -- an address has an `@`, a phone number does
 * not. What is printed is always the service's masked value.
 */
export function destination(masked: string): string {
  const channel = masked.includes('@') ? t('code.channel.email') : t('code.channel.sms')
  return `${channel} ${masked}`
}
