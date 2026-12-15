// Privacy policy and terms. PLACEHOLDER TEXT: TODO legal review before launch
// (COPPA in the US, PIPEDA and provincial laws in Canada). Kept here, next to
// strings.js, so a French version can be added the same way.

import { BRAND, SUPPORT_EMAIL } from '../strings.js'

export const UPDATED = '2026-12-15'
const PRIVACY_EMAIL = 'privacy@prairiesums.example' // TODO: real address

export const privacy = [
  {
    h: 'The short version',
    p: [
      `${BRAND} is built to collect as little as possible. Children never create accounts, never type an email or a password, and are known to us only by a nickname chosen by their parent.`,
      'We have no ads, no third-party trackers and no analytics cookies. We never sell or share personal information.',
    ],
  },
  {
    h: 'What we collect',
    p: [
      'Parent and teacher accounts: email address, password (stored hashed; we can’t read it), country, and whether you are a parent or a teacher. Parents confirm they are the parent or guardian when signing up.',
      'Child profiles (parent accounts only): a nickname, a grade, an avatar picture from our list and a colour. Please use a nickname or first name only. We do not ask for last names, birthdays, photos, schools or locations.',
      'Practice results: which skill was practised, the answers typed in, the score and the time taken. Answers to each question are deleted after 90 days; scores are kept for progress charts until you delete them.',
      'Billing (Premium only): handled by Stripe. We never see or store card numbers; we keep only a Stripe customer reference and the subscription status.',
      'Visitors who try a sample worksheet without an account: nothing is stored.',
    ],
  },
  {
    h: 'Teachers',
    p: [
      `Teacher accounts only print worksheets. Teachers do not enter student names or any other student information, and we do not store any. Printed sheets show a small ${BRAND} footer with our web address.`,
    ],
  },
  {
    h: 'Cookies',
    p: [
      'We use one session cookie to keep you logged in and one security cookie (CSRF). The browser also remembers a few settings on your device, such as your country and whether the timer is shown. No advertising or tracking cookies.',
    ],
  },
  {
    h: 'Your choices',
    p: [
      'Parents can edit or delete any child profile at any time; deleting a profile deletes all of that child’s worksheets and stats.',
      'You can delete your whole account from your account settings. This deletes everything and cancels any subscription.',
    ],
  },
  {
    h: 'Where data is stored',
    p: [
      'Our servers and database are run by our hosting provider in the United States. Data is sent over encrypted connections (HTTPS) and backed up daily.',
    ],
  },
  {
    h: 'Contact',
    p: [`Questions about privacy: ${PRIVACY_EMAIL} (TODO: real address).`],
  },
]

export const terms = [
  {
    h: `Using ${BRAND}`,
    p: [
      `${BRAND} provides math practice worksheets for children from kindergarten to grade 8. Accounts are for adults: parents or guardians, and teachers. Children use the app through their parent’s account.`,
      'Keep your password private. If you set a parent PIN, it is a convenience lock for your children, not a security feature.',
    ],
  },
  {
    h: 'Free plan, Premium and teacher accounts',
    p: [
      'The free plan has limits described on the pricing page. Premium is a subscription billed monthly or yearly through Stripe; you can cancel at any time and keep Premium until the end of the period you paid for.',
      `Refunds: if you cancel a yearly plan early, you can ask for a prorated refund of the unused days (the amount you paid × days left ÷ days in the year), in the currency you paid, by writing to ${SUPPORT_EMAIL} (TODO: real address). Monthly plans are not refunded; Premium continues until the end of the month you paid for. This does not limit any refund rights you have under the law where you live.`,
      'Teacher accounts are free and include printing features. Printed sheets carry our name and web address. Teacher accounts must not be used to store information about students.',
    ],
  },
  {
    h: 'Worksheets',
    p: [
      'You may print and copy worksheets for your own children or your own class. Please do not resell them or remove the footer.',
      'We check answers automatically and work hard to make them correct, but the service is provided as is.',
    ],
  },
  {
    h: 'Changes',
    p: ['We may update these terms; we will tell account holders by email about important changes.'],
  },
]
