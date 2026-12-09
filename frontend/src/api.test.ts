import { describe, expect, it } from 'vitest'
import { defaults, safeCsv, utf8Size } from './api'

describe('client contracts', () => {
  it('counts actual UTF-8 bytes', () => expect(utf8Size('🧪é')).toBe(6))
  it('defaults to protected classical median', () => {
    expect(defaults).toMatchObject({ predictor:'median',policy:'uniform',threshold:1,allow_hia:false })
  })
  it('quotes aggregate CSV and neutralizes formula prefixes', () => {
    expect(safeCsv([{name:'=1+1',value:3},{name:'a"b',value:null}],['name','value']))
      .toBe('"name","value"\n"\'=1+1","3"\n"a""b",""')
  })
})
