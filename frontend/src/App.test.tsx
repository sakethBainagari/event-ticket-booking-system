import { render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { expect, test } from 'vitest'
import { App } from './App'

test('the root route displays the Eventora brand and tagline', () => {
  render(<MemoryRouter><App /></MemoryRouter>)
  expect(screen.getByRole('heading', { name: 'Eventora' })).toBeVisible()
  expect(screen.getByText('Discover. Book. Experience.')).toBeVisible()
})
