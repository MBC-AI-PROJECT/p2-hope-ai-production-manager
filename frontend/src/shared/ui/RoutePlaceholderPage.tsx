import Card from './Card'

type RoutePlaceholderPageProps = {
  title: string
}

function RoutePlaceholderPage({ title }: RoutePlaceholderPageProps) {
  return (
    <div className="grid grid-cols-4 gap-4 p-4 sm:p-6 lg:grid-cols-8 xl:grid-cols-12">
      <section className="col-span-full" aria-labelledby="placeholder-title">
        <h2
          id="placeholder-title"
          className="mb-4 text-2xl font-bold text-navigation"
        >
          {title}
        </h2>
        <Card className="p-5 sm:p-6">
          <p className="font-medium text-text">화면 연결용 Placeholder</p>
          <p className="mt-2 text-muted-text">
            실제 업무 기능과 API 연동은 다음 단계에서 진행합니다.
          </p>
        </Card>
      </section>
    </div>
  )
}

export default RoutePlaceholderPage
