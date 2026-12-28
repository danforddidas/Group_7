import { useEffect, useState } from 'react'
import banner1 from '../assets/banner1.jpg'
import banner2 from '../assets/banner2.jpg'
import banner3 from '../assets/banner3.jpg'
import banner4 from '../assets/banner4.jpg'

const SLIDES = [
  { src: banner1, alt: 'Step 1: create your account' },
  { src: banner2, alt: 'Step 2: group projects, submit once' },
  { src: banner3, alt: 'Step 3: submit once, supervisors notified' },
  { src: banner4, alt: 'Step 4: your project on your phone' },
]

export default function BannerCarousel({ tall = false }) {
  const [index, setIndex] = useState(0)
  const [paused, setPaused] = useState(false)

  // move to the next banner every 4 seconds
  useEffect(() => {
    if (paused) return
    const timer = setInterval(() => setIndex((i) => (i + 1) % SLIDES.length), 4000)
    return () => clearInterval(timer)
  }, [paused])

  const go = (n) => setIndex((n + SLIDES.length) % SLIDES.length)

  return (
    <div className={tall ? 'carousel tall' : 'carousel'}
         onMouseEnter={() => setPaused(true)}
         onMouseLeave={() => setPaused(false)}>
      <div className="carousel-track" style={{ transform: `translateX(-${index * 100}%)` }}>
        {SLIDES.map((s) => (
          <div className="slide" key={s.src}>
            <img src={s.src} alt="" aria-hidden="true" className="slide-bg" />
            <img src={s.src} alt={s.alt} className="slide-fg" />
          </div>
        ))}
      </div>
      <button type="button" className="arrow left" onClick={() => go(index - 1)}
              aria-label="Previous banner">&#10094;</button>
      <button type="button" className="arrow right" onClick={() => go(index + 1)}
              aria-label="Next banner">&#10095;</button>
      <div className="dots">
        {SLIDES.map((_, i) => (
          <span key={i} className={i === index ? 'dot active' : 'dot'} onClick={() => go(i)} />
        ))}
      </div>
    </div>
  )
}