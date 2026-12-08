import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'
import { resolveDjangoOrigin } from '../src/lib/django-origin.ts'

test('Vercel habilita deploy Git somente da main', () => {
  const config = JSON.parse(readFileSync(new URL('../vercel.json', import.meta.url), 'utf8'))
  assert.deepEqual(config.git.deploymentEnabled, { '*': false, main: true })
})

test('Render acompanha commits da main incluindo arquivos fora de backend', () => {
  // Contrato textual do Blueprint; não substitui validação/sincronização no Render.
  const config = readFileSync(new URL('../../render.yaml', import.meta.url), 'utf8')
  assert.match(config, /^    branch: main$/m)
  assert.match(config, /^    autoDeployTrigger: commit$/m)
  assert.match(config, /^    rootDir: backend$/m)
  assert.match(config, /    buildFilter:\n      paths:\n        - "\*\*"/)
})

test('desenvolvimento preserva API local e origem normalizada', () => {
  assert.equal(resolveDjangoOrigin(undefined), 'http://127.0.0.1:8000')
  assert.equal(resolveDjangoOrigin('https://synthetic-api.onrender.com/'), 'https://synthetic-api.onrender.com')
})

test('Vercel exige API explícita HTTPS sem fallback para localhost', () => {
  for (const value of [undefined, '', 'http://synthetic-api.onrender.com', 'https://localhost']) {
    assert.throws(() => resolveDjangoOrigin(value, true), /DJANGO_API_URL/)
  }
  assert.equal(resolveDjangoOrigin('https://synthetic-api.onrender.com', true), 'https://synthetic-api.onrender.com')
})

test('origem rejeita caminhos, credenciais, query e fragmento sem expor valores no erro', () => {
  for (const value of ['not-a-url', 'https://synthetic-api.onrender.com/api/',
    'https://synthetic:private-value@synthetic-api.onrender.com',
    'https://synthetic-api.onrender.com/?token=private-value',
    'https://synthetic-api.onrender.com/#private-value', 'ftp://synthetic-api.onrender.com']) {
    assert.throws(() => resolveDjangoOrigin(value), error => {
      assert.match(error.message, /DJANGO_API_URL/)
      assert.doesNotMatch(error.message, /private-value/)
      return true
    })
  }
})
