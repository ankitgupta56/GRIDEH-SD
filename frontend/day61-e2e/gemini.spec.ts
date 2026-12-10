import { expect, test } from '@playwright/test'
import { mkdir } from 'node:fs/promises'
import { resolve } from 'node:path'

const screenshots = resolve('../artifacts/figures/day61/mocked')

test('admin login and replacement controls display only the opaque identifier',async ({page})=>{
  let authenticated=false
  const status={
    state:'available',enabled:true,model:'gemini-3.5-flash-lite',key_identifier:'••••-demo-id',
    last_success:null,last_error:null,successful_requests:0,failed_requests:0,attempts_today:0,
    daily_application_budget:15,offline_fallback:true,
  }
  await page.route('**/api/v1/**',async route=>{
    const path=new URL(route.request().url()).pathname
    if(path.endsWith('/capabilities')) return route.fulfill({json:{mode:'demo',admin_configured:true}})
    if(path.endsWith('/admin/status')) return authenticated
      ? route.fulfill({json:status}) : route.fulfill({status:401,json:{}})
    if(path.endsWith('/admin/login')) {
      authenticated=true
      return route.fulfill({json:{authenticated:true}})
    }
    if(path.endsWith('/admin/key')) {
      status.key_identifier='••••-new-id'
      return route.fulfill({json:{validated:true,activated:true,key_identifier:status.key_identifier}})
    }
    return route.fulfill({status:404})
  })
  await page.goto('/admin')
  await expect(page.getByRole('heading',{name:'Provider status'})).toHaveCount(0)
  await page.getByLabel('Administrator password').fill('fixture administration password')
  await page.getByRole('button',{name:'Sign in'}).click()
  await expect(page.getByText('••••-demo-id')).toBeVisible()
  await page.getByLabel('Replacement API key').fill('fixture-replacement-value-61')
  await page.getByRole('button',{name:'Validate and replace'}).click()
  await expect(page.getByText('••••-new-id')).toBeVisible()
  await expect(page.getByLabel('Replacement API key')).toHaveValue('')
  await mkdir(screenshots,{recursive:true})
  await page.screenshot({path:resolve(screenshots,'admin-masked.png')})
})

test('Gemini consent, byte preview and offline fallback display in the report studio',async ({page})=>{
  let generation=0
  await page.route('**/api/v1/**',async route=>{
    const path=new URL(route.request().url()).pathname
    if(path.endsWith('/capabilities')) return route.fulfill({json:{mode:'demo',gemini:true}})
    if(path.endsWith('/models')||path.endsWith('/samples')) return route.fulfill({json:[]})
    if(path.endsWith('/inspect')) return route.fulfill({json:{width:320,height:320}})
    if(path.endsWith('/generate')){
      generation++
      expect(route.request().postDataJSON().consent).toBe(true)
      return route.fulfill({json:{
        report_id:'fixture-session-report',fallback:generation>1,
        report:{report_id:'SYN-fixture',method:generation===1?'gemini':'offline_template',
          findings:'Fictional striped phantom.',impression:'Synthetic placeholder.'},
        fit:{fits:true,required_bytes:420,available_bytes:6000,shortened:false},
      }})
    }
    return route.fulfill({status:404})
  })
  await page.goto('/report')
  await page.getByLabel('Provider').selectOption('gemini')
  await expect(page.getByRole('button',{name:'Generate report'})).toBeDisabled()
  await page.getByText('Consent to send fictional scenario fields only').check()
  await page.getByRole('button',{name:'Generate report'}).click()
  await expect(page.getByLabel('Fictional findings')).toHaveValue('Fictional striped phantom.')
  await expect(page.getByText('420 of 6000 payload bytes',{exact:false})).toBeVisible()
  await expect(page.getByRole('button',{name:'Embed and verify'})).toBeDisabled()
  await mkdir(screenshots,{recursive:true})
  await page.screenshot({path:resolve(screenshots,'gemini-review.png')})
  await page.getByRole('button',{name:'Generate report'}).click()
  await expect(page.getByText('An offline template was used.',{exact:false})).toBeVisible()
  await page.screenshot({path:resolve(screenshots,'offline-fallback.png')})
})
