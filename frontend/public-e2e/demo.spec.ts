import { expect, test, type Page } from '@playwright/test'
import { mkdir } from 'node:fs/promises'
import { resolve } from 'node:path'

const environment = new URL(process.env.GRIDEH_PUBLIC_URL!).hostname === '127.0.0.1' ? 'local' : 'hosted'
const output = resolve('../artifacts/figures/day6/screenshots', environment)

async function shot(page:Page, name:string) {
  await mkdir(output,{recursive:true})
  await expect(page.getByText('Synthetic demo',{exact:true})).toBeVisible()
  await page.screenshot({path:resolve(output,name+'.png'),animations:'disabled'})
}

// Account for the shared production request budget between synthetic workflows.
const settleBudget = (page:Page) => page.waitForTimeout(1300)

test('production embedding and recovery workflows',async ({page})=>{
  for(const kind of ['text','image','report']){
    await page.goto('/'+kind)
    await expect(page.getByLabel('Synthetic sample')).toHaveValue('brain-mri')
    await expect(page.getByAltText('Selected cover')).toHaveAttribute(
      'src', '/api/v1/demo/samples/brain-mri',
    )
    await expect(page.getByLabel('Upload grayscale cover PNG')).toHaveCount(0)
    if(kind==='text') await page.getByLabel('Message').fill('नमस्ते 🧪 Exact UTF-8')
    if(kind==='image') await page.getByLabel('Synthetic secret').selectOption('color')
    if(kind==='report'){
      await expect(page.locator('option[value=gemini]')).toBeDisabled()
      await expect(page.getByRole('button',{name:'Embed and verify'})).toBeDisabled()
      await page.getByRole('button',{name:'Generate report'}).click()
      await expect(page.getByRole('button',{name:'I reviewed and approve this report'})).toBeVisible()
      await shot(page,'report-review')
      await page.getByRole('button',{name:'I reviewed and approve this report'}).click()
      await expect(page.getByRole('button',{name:'Report approved'})).toBeVisible()
    }
    await page.getByRole('button',{name:'Check capacity'}).click()
    await expect(page.getByText('Payload fits')).toBeVisible()
    await shot(page,kind+'-capacity')
    await page.getByRole('button',{name:'Embed and verify'}).click()
    await expect(page.getByText('Exact round trip verified')).toBeVisible()
    await shot(page,kind+'-embed')
    await page.getByRole('link',{name:'Extract and verify'}).click()
    await page.getByRole('button',{name:'Extract and recover'}).click()
    await expect(page.getByText('Recovery verified')).toBeVisible()
    if(kind==='text') await expect(page.getByTestId('recovered-text')).toHaveText('नमस्ते 🧪 Exact UTF-8')
    if(kind==='image') await expect(page.getByAltText('Recovered secret')).toBeVisible()
    if(kind==='report') await expect(page.getByText(/offline_template/)).toBeVisible()
    const download=page.waitForEvent('download')
    await page.getByRole('link',{name:'Download recovered cover'}).click()
    expect((await download).suggestedFilename()).toMatch(/\.png$/)
    await shot(page,kind+'-recovery')
    await settleBudget(page)
  }
  await page.goto('/text')
  await page.getByLabel('Synthetic sample').selectOption('smooth')
  await page.getByLabel('Lossless compression').uncheck()
  await page.getByLabel('Message').fill('x'.repeat(20000))
  await page.getByRole('button',{name:'Embed and verify'}).click()
  await expect(page.getByRole('alert').filter({hasText:'Capacity rejected'})).toBeVisible()
  await shot(page,'capacity-rejected')
})

test('production navigation, figures, chart exports and responsive themes',async ({page})=>{
  for(const [path,name] of [['/','home'],['/overview','overview'],['/models','models'],['/dataset','dataset'],['/training','training'],['/evaluation','evaluation'],['/capacity','capacity'],['/methods','methodology'],['/settings','settings']]){
    await page.goto(path)
    await expect(page.getByRole('heading',{level:1})).toBeVisible()
    if(['/overview','/dataset','/training','/evaluation','/capacity'].includes(path)) await expect(page.getByRole('img').first()).toBeVisible()
    await shot(page,name)
    await settleBudget(page)
  }
  await page.goto('/overview')
  for(const ext of ['PNG','CSV']){
    const download=page.waitForEvent('download')
    await page.getByRole('button',{name:'Download chart '+ext}).first().click()
    expect((await download).suggestedFilename()).toMatch(new RegExp('\\.'+ext.toLowerCase()+'$'))
  }
  await page.goto('/regions')
  await page.getByLabel('Synthetic sample').selectOption('blocks')
  await page.getByRole('button',{name:'Analyze regions'}).click()
  await expect(page.getByAltText('Computed region map')).toBeVisible()
  await shot(page,'computed-regions')
  await page.goto('/gallery')
  await expect(page.getByText('12 matching figures')).toBeVisible()
  await page.getByLabel('Figure category').selectOption('Computational regions')
  await expect(page.getByText('LOI / LIA',{exact:true})).toBeVisible()
  await settleBudget(page)
  await page.getByRole('button',{name:/Colored computational region map/}).click()
  const regionMap=page.getByRole('img',{name:'Colored computational region map'})
  await expect(regionMap).toBeVisible({timeout:20000})
  await expect.poll(() => regionMap.evaluate((image:HTMLImageElement)=>image.naturalWidth),{timeout:20000}).toBe(320)
  await shot(page,'region-gallery')
  await settleBudget(page)
  await page.getByRole('button',{name:'Interactive research visualizations'}).click()
  await expect(page.locator('.gallery-list button')).toHaveCount(79)
  await shot(page,'interactive-gallery')
  await page.getByRole('button',{name:'Toggle color theme'}).click()
  await expect(page.locator('html')).toHaveAttribute('data-theme','light')
  await shot(page,'light-theme')
  await page.setViewportSize({width:820,height:1024})
  await shot(page,'tablet-gallery')
  await page.setViewportSize({width:390,height:844})
  await page.getByRole('button',{name:'Open navigation'}).click()
  await shot(page,'mobile-navigation')
  await page.getByRole('navigation').getByRole('link',{name:'Text-in-Image'}).click()
  await expect(page.getByRole('heading',{name:'Text-in-Image',exact:true})).toBeVisible()
  expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(390)
  await shot(page,'mobile-text')
})
