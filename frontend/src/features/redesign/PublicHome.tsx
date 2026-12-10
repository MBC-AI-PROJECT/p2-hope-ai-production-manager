import { ArrowRight } from 'lucide-react'
import { Link } from 'react-router-dom'
import PortfolioShowcase from '../dashboard/PortfolioShowcase'
import './editorial.css'

export default function PublicHome() {
  return (
    <main className="editorial editorial-public">
      <header className="public-header">
        <Link className="public-brand" to="/">HOPE / STUDIO</Link>
        <nav aria-label="스튜디오 메뉴" className="public-nav">
          <a href="#about">ABOUT</a>
          <a href="#work">WORK</a>
          <a href="#contact">CONTACT</a>
        </nav>
        <div className="public-entry">
          <Link to="/client" className="editorial-button">CLIENT</Link>
          <Link to="/admin" className="editorial-button editorial-button-secondary">ADMIN</Link>
        </div>
      </header>

      <section className="public-hero" aria-labelledby="public-title">
        <div className="public-hero-copy">
          <p className="public-kicker">A BETTER WAY TO PRODUCE.</p>
          <h1 id="public-title">좋은 영상은<br />좋은 대화에서.</h1>
          <p className="public-lead">
            제작 문의부터 검토와 결정까지.<br />
            사람과 AI가 함께 일하는 새로운 사무실.
          </p>
          <div className="public-hero-actions">
            <Link to="/client/inquiry" className="editorial-button">
              제작 문의하기 <ArrowRight size={18} aria-hidden="true" />
            </Link>
            <a href="#about">OUR APPROACH</a>
          </div>
        </div>

        <figure className="public-film-frame">
          <div className="public-film-scene" aria-hidden="true">
            <span className="public-film-sun" />
            <span className="public-film-ridge" />
            <span className="public-film-foreground" />
            <span className="public-film-tripod" />
            <span className="public-film-camera" />
          </div>
          <figcaption>STUDIO / PEOPLE / PRODUCTION</figcaption>
        </figure>
      </section>

      <section id="about" className="public-section" aria-labelledby="about-title">
        <h2 id="about-title">제작은 대화에서 시작합니다</h2>
        <p>필요한 영상을 이야기해 주세요. 영상의 목적을 함께 살피고, 기획부터 제작과 납품까지 차근차근 진행합니다.</p>
      </section>
      <div id="work"><PortfolioShowcase showProjectLinks={false} /></div>
      <footer id="contact" className="public-section public-contact">
        <h2>제작팀과 이야기하기</h2>
        <Link to="/client/inquiry" className="editorial-button">제작 문의하기 <ArrowRight size={18} aria-hidden="true" /></Link>
      </footer>
    </main>
  )
}
