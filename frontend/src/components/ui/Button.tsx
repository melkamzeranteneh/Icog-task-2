import React from 'react'

export default function Button({ children, ...props }: React.ButtonHTMLAttributes<HTMLButtonElement>) {
  return (
    <button {...props} className={`px-3 py-2 rounded bg-sky-600 text-white ${props.className ?? ''}`}>{children}</button>
  )
}
