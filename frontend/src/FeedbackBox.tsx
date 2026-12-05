import { useState } from 'react'
import { sendFeedback } from './api'
import { ErrorBox } from './components'
import { buttonCls, cardCls, inputCls } from './styles'
import type { FeedbackOut } from './types'
import { useRequest } from './useRequest'

const OPTIONS: [string, string][] = [
  ['correct', 'The assessment looks right'],
  ['incorrect', 'The assessment looks wrong'],
  ['unsure', 'Not sure'],
]

export default function FeedbackBox({ id }: { id: string }) {
  const [rating, setRating] = useState('unsure')
  const [comment, setComment] = useState('')
  const req = useRequest<FeedbackOut>()

  return (
    <section className={`${cardCls} mt-6`}>
      <h3 className="font-semibold text-[#17233C]">Feedback</h3>
      {req.data ? (
        <p className="mt-2 text-sm text-slate-600">
          Thank you. Your feedback is stored with this analysis for review. It does not change the
          models automatically.
        </p>
      ) : (
        <form
          className="mt-2 space-y-3"
          onSubmit={(e) => {
            e.preventDefault()
            void req.run(() => sendFeedback(id, rating, comment))
          }}
        >
          <div className="flex flex-wrap gap-4 text-sm">
            {OPTIONS.map(([value, label]) => (
              <label key={value} className="flex items-center gap-2">
                <input type="radio" name="rating" checked={rating === value} onChange={() => setRating(value)} />
                {label}
              </label>
            ))}
          </div>
          <label htmlFor="fb-comment" className="block text-xs text-[#718096]">
            Optional comment (max 500 characters). Do not include personal information.
          </label>
          <textarea id="fb-comment" className={`${inputCls} h-20`} maxLength={500}
            value={comment} onChange={(e) => setComment(e.target.value)} />
          <button className={buttonCls} disabled={req.loading}>Send feedback</button>
          <ErrorBox error={req.error} requestId={req.requestId} />
        </form>
      )}
    </section>
  )
}