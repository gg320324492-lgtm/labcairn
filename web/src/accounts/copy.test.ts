// @vitest-environment node
import { createHash } from 'node:crypto'

import { describe, expect, it } from 'vitest'

import { BRAND, COPY, destination, t } from './copy'

/**
 * The account surfaces' words are the approved design's own.
 *
 * **The keys.** The design names every key the interface says
 * (`docs/design/accounts-ui-2026-12-10.md` section 13.2), and the table carries
 * those and no others: a sentence added without a key in the design, or a key
 * the design names and the table dropped, fails here.
 *
 * **The sentences.** They are the prototype's, copied and not paraphrased, and
 * the digest is the one measured on the prototype's own table (sha256 of the
 * canonical JSON, keys sorted). A sentence that changes fails until the digest is
 * re-measured against the prototype, so an edit is a decision and not a drift.
 * The product's own name is not in the table -- it is a proper noun, not a
 * sentence -- and the digest covers it where the prototype holds it.
 */

const DESIGN_KEYS: readonly string[] = [
  'account.action.back_to_project',
  'account.action.change_password',
  'account.action.changing_password',
  'account.action.save_name',
  'account.action.saving_name',
  'account.action.sign_out',
  'account.avatar.caption',
  'account.error.current_password_required',
  'account.error.current_password_wrong.body',
  'account.error.current_password_wrong.title',
  'account.error.name_refused.title',
  'account.error.name_required',
  'account.error.new_password_required',
  'account.error.password_same.body',
  'account.error.password_same.title',
  'account.error.unreachable.body',
  'account.error.unreachable.title',
  'account.eyebrow',
  'account.field.account_name',
  'account.field.account_name.note',
  'account.field.created_at',
  'account.field.current_password',
  'account.field.display_name',
  'account.field.display_name.help',
  'account.field.new_password',
  'account.field.password_changed_at',
  'account.lead',
  'account.organization.joined_at',
  'account.organization.name',
  'account.organization.role',
  'account.organization.role.member',
  'account.organization.role.owner',
  'account.organization.rule',
  'account.password.help',
  'account.password.lead',
  'account.password.rule.max',
  'account.password.rule.min',
  'account.session.current',
  'account.session.signed_in_at',
  'account.status.name_saved',
  'account.status.password_changed',
  'account.tab.identity',
  'account.tab.organization',
  'account.tab.password',
  'account.tab.session',
  'account.title',
  'app.descriptor',
  'banner.action.signin',
  'banner.expired',
  'chip.expired',
  'chip.signing_out',
  'code.action.resend',
  'code.action.resend_in',
  'code.channel.email',
  'code.channel.sms',
  'code.error.attempts.body',
  'code.error.attempts.title',
  'code.error.expired.body',
  'code.error.expired.title',
  'code.error.invalid.body',
  'code.error.invalid.title',
  'code.error.required',
  'code.field',
  'code.notice.resent',
  'expiry.action.continue',
  'expiry.warning.body',
  'expiry.warning.title',
  'gate.action.later',
  'join.action.ok',
  'join.lead',
  'join.refused.body',
  'join.refused.title',
  'join.title',
  'menu.account_settings',
  'menu.action.cancel',
  'menu.action.sign_out_confirm',
  'menu.aria',
  'menu.sign_out',
  'menu.sign_out_confirm',
  'recover.action.reset',
  'recover.action.resetting',
  'recover.action.send',
  'recover.lead.request',
  'recover.lead.reset',
  'recover.step.request',
  'recover.step.reset',
  'recover.title.request',
  'recover.title.reset',
  'signin.action.change_account',
  'signin.action.checking',
  'signin.action.create_account',
  'signin.action.forgot_password',
  'signin.action.hide_password',
  'signin.action.join_with_code',
  'signin.action.retry_in',
  'signin.action.show_password',
  'signin.action.submit',
  'signin.action.submitting',
  'signin.error.account_required',
  'signin.error.credentials.body',
  'signin.error.credentials.title',
  'signin.error.password_required',
  'signin.error.rate_limited.body',
  'signin.error.rate_limited.title',
  'signin.error.unreachable.body',
  'signin.error.unreachable.title',
  'signin.field.account',
  'signin.field.password',
  'signin.field.stay_signed_in',
  'signin.footer.have_account',
  'signin.footer.open_signup',
  'signin.footnote',
  'signin.lead.first',
  'signin.lead.reauth',
  'signin.lead.returning',
  'signin.notice.expired.body',
  'signin.notice.expired.title',
  'signin.notice.password_reset',
  'signin.notice.revoked',
  'signin.notice.signed_out',
  'signin.title',
  'signin.title.reauth',
  'signup.action.change_account',
  'signup.action.create_organization',
  'signup.action.entering',
  'signup.action.join_confirm',
  'signup.action.join_organization',
  'signup.action.next',
  'signup.action.sending',
  'signup.action.verify',
  'signup.action.verifying',
  'signup.choice.create',
  'signup.choice.join',
  'signup.error.account_required',
  'signup.error.invite_code_invalid.title',
  'signup.error.invite_code_required',
  'signup.error.organization_name_refused.title',
  'signup.error.organization_name_required',
  'signup.field.invite_code',
  'signup.field.organization_name',
  'signup.field.organization_name.help',
  'signup.join.resolved',
  'signup.lead.account',
  'signup.lead.organization',
  'signup.lead.verify',
  'signup.step.account',
  'signup.step.organization',
  'signup.step.verify',
  'signup.title.account',
  'signup.title.organization',
  'signup.title.verify',
]

const PROTOTYPE_DIGEST = '6ed7aa3c35876a624b8412c378019c095fdf74d3d843b7ff262c0b4564abcf19'

describe('the account words', () => {
  it('carry every key the design names, and no other', () => {
    expect(Object.keys(COPY).sort()).toEqual([...DESIGN_KEYS].sort())
  })

  it('are the prototype sentences, to the digest measured on the prototype', () => {
    const table: Record<string, string> = { 'app.name': BRAND, ...COPY }
    const sorted = Object.fromEntries(
      Object.entries(table).sort(([left], [right]) => (left < right ? -1 : left > right ? 1 : 0)),
    )
    const digest = createHash('sha256').update(JSON.stringify(sorted), 'utf8').digest('hex')
    expect(digest).toBe(PROTOTYPE_DIGEST)
  })

  it('take every number and name as a parameter', () => {
    expect(t('signin.field.stay_signed_in', { days: 30 })).toBe('在这台设备上保持登录（30 天）')
    expect(t('signup.lead.verify', { destination: '邮箱 l***o@example.com', minutes: 10 })).toBe(
      '如果这个邮箱或手机号还没有注册，验证码已发送至 邮箱 l***o@example.com，10 分钟内有效。',
    )
  })

  it('leave a placeholder no parameter fills', () => {
    expect(t('code.action.resend_in')).toBe('{seconds} 秒后可重新获取')
  })

  it('read the channel from the shape of the service masked destination', () => {
    expect(destination('l***o@example.com')).toBe('邮箱 l***o@example.com')
    expect(destination('1*******4')).toBe('手机 1*******4')
  })
})
