import { test, expect, type Page } from '@playwright/test'

// The forms, the newsletter bar and the search were WordPress features. These
// check the replacements: public/ffc-mail-forms.js and public/ffc-site-search.js.

test.beforeEach(async ({ context, baseURL }) => {
  const url = new URL(baseURL || 'http://localhost:3000').origin
  await context.addCookies([{ name: 'cookie-consent', value: 'declined', url }])
})

const titles = (page: Page) => page.locator('#main article .entry-title').allInnerTexts()

test('booking form asks for what is missing, then hands over a filled-in email', async ({
  page,
}) => {
  await page.goto('/book-your-visit-now/')
  const form = page.locator('#ffc-booking')
  const send = form.locator('input[type="submit"]')
  await send.click()
  await expect(form.getByText('This is a required field.')).toHaveCount(11)

  await form.getByLabel('First Name').fill('Ana')
  await form.getByLabel('Last Name').fill('Test')
  await form.getByLabel('Facility or Community Name').fill('Maple Court')
  await form.getByLabel('Email').fill('not an address')
  await form.getByLabel('Phone').fill('303-555-0100')
  await form.getByLabel('#1 Date Preferred').fill('2027-05-04')
  await form.getByLabel('#1 Preferred Time').fill('10 AM')
  await form.getByLabel('#2 Date Preferred').fill('2027-05-05')
  await form.getByLabel('#2 Preferred Time').fill('2 PM')
  await form.getByLabel('How Much Can your Community Afford?').fill('$100')
  await form.getByLabel('Tell us about your community').fill('Memory care, 20 people')
  await send.click()
  await expect(form.getByText('Please enter a valid email address!')).toHaveCount(1)
  await form.getByLabel('Email').fill('ana@example.org')
  await send.click()
  await expect(page.getByRole('status')).toContainText('letsdanceactivities@gmail.com')
})

test('newsletter form and bar need an email address, then show the next step', async ({ page }) => {
  await page.goto('/sign-up-for-the-newsletter/')
  const form = page.locator('#main form')
  await form.getByRole('button', { name: 'Subscribe' }).click()
  await expect(form.getByText('This is a required field.')).toHaveCount(1)
  await form.getByLabel('Email address').fill('ana@example.org')
  await form.getByRole('button', { name: 'Subscribe' }).click()
  await expect(page.getByRole('status')).toContainText('One step left')

  const bar = page.locator('#mailchimp-top-bar')
  await bar.locator('input[type="email"]').fill('ana@example.org')
  await bar.locator('input[type="submit"]').click()
  await expect(page.getByRole('button', { name: 'Close' })).toBeVisible()
})

test('header search finds pages the way WordPress did', async ({ page }) => {
  await page.goto('/fees-money/')
  await page.locator('#search-toggle').click()
  await page.locator('#search-box input').fill('handpan')
  await page.locator('#search-box input').press('Enter')
  await expect(page.locator('h1.page-title')).toHaveText('Search Results for: handpan')
  await expect(page.locator('#main article').first()).toBeVisible()
  expect((await titles(page))[0]).toMatch(/handpan/i)
  await page.locator('#main article .entry-title a').first().click()
  await expect(page.locator('h1.page-title')).toContainText(/handpan/i)
})

test('every page can be found by its own title', async ({ page, request, baseURL }) => {
  const list = await (await request.get(`${baseURL}/ffc-search-index.json`)).json()
  expect(list.length).toBeGreaterThan(60)
  for (const item of list) {
    await page.goto(`/search/?s=${encodeURIComponent(item.title)}`)
    const links = page.locator('#main article .entry-title a')
    await expect(links.first()).toBeVisible()
    const found = await links.evaluateAll((all) =>
      all.map((a) => new URL((a as HTMLAnchorElement).href).pathname)
    )
    expect(found, item.title).toContain('/' + item.url)
  }
})

test('no matches, and an empty search', async ({ page }) => {
  await page.goto('/search/?s=zzqqxx')
  await expect(page.getByText('No Posts Found.')).toBeVisible()
  await page.goto('/search/?s=')
  await expect(page.locator('#main article')).toHaveCount(10)
  await page.getByRole('link', { name: 'Previous Page' }).click()
  await expect(page).toHaveURL(/paged=2/)
  await expect(page.locator('#main article')).toHaveCount(10)
})

test('old WordPress addresses reach the right page', async ({ page }) => {
  await page.goto('/?p=693')
  await expect(page).toHaveURL(/\/may-2018-news/)
  await page.goto('/?s=dementia')
  await expect(page).toHaveURL(/\/search/)
})
