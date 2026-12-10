/**
 * The account shapes the service answers with.
 *
 * These are the routes' response models, not a second contract: the names
 * are the JSON names, and a change here that the service did not make is a
 * change the service will refuse to accept on the next request.
 */

export interface Policy {
  password_min_length: number
  password_max_length: number
  code_length: number
  code_lifetime_minutes: number
  resend_cooldown_seconds: number
  max_code_attempts: number
  idle_timeout_minutes: number
  absolute_lifetime_days: number
}

export interface Organization {
  organization_id: string
  display_name: string
  role: string
}

export interface AccountSession {
  session_id: string
  stay_signed_in: boolean
  created_at: string
  idle_expires_at: string
  absolute_expires_at: string
}

export interface Account {
  account_id: string
  display_name: string
  destination: string
  created_at: string
  password_changed_at: string
  organization: Organization
  session: AccountSession
}

export interface Challenge {
  challenge_id: string
  destination: string
  purpose: string
  expires_in_minutes: number
  resend_after_seconds: number
  code_length: number
}

export interface Invite {
  code: string
  role: string
  organization_id: string
  organization_display_name: string
  expires_at: string
  revoked: boolean
}

/** The refusal a route answers with: a stable reason and a sentence. */
export interface RefusalBody {
  reason: string
  detail: string
}
