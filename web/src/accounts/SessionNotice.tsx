/**
 * The two banners the frame draws in its banner slot, under the top bar.
 *
 * **The warning** appears five minutes before the service's deadline. It
 * changes nothing on the page: it does not move the focus, does not blur a
 * field and does not scroll, so a reader who is typing keeps typing. The
 * page's own requests extend the session as a side effect, so a reader who
 * is working never sees it.
 *
 * **The expired banner** is drawn once the session has ended and the gate
 * has been dismissed for now. The page is read-only until the reader signs
 * in again.
 */

import type { JSX } from 'react'

import { t } from './copy'
import { Icon } from './Icons'

interface ExpiryBannerProps {
  readonly minutes: number
  readonly busy: boolean
  readonly onContinue: () => void
  readonly onSignOut: () => void
}

/** The warning that the session is about to end. */
export function ExpiryBanner({
  minutes,
  busy,
  onContinue,
  onSignOut,
}: ExpiryBannerProps): JSX.Element {
  return (
    <div className="expiry-banner" role="alert">
      <Icon name="clock" />
      <div className="expiry-banner__text">
        <p className="expiry-banner__title">{t('expiry.warning.title', { minutes })}</p>
        <p className="expiry-banner__body">{t('expiry.warning.body')}</p>
      </div>
      <div className="expiry-banner__actions">
        <button
          className="button button--sm button--primary"
          type="button"
          disabled={busy}
          onClick={onContinue}
        >
          {t('expiry.action.continue')}
        </button>
        <button className="button button--sm" type="button" onClick={onSignOut}>
          {t('account.action.sign_out')}
        </button>
      </div>
    </div>
  )
}

/** The banner a page whose session has ended carries. */
export function ExpiredBanner({ onSignIn }: { readonly onSignIn: () => void }): JSX.Element {
  return (
    <div className="expired-banner" role="status">
      <Icon name="clock" />
      <span>{t('banner.expired')}</span>
      <button className="button button--sm" type="button" onClick={onSignIn}>
        {t('banner.action.signin')}
      </button>
    </div>
  )
}
