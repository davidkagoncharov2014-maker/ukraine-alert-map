#include <QApplication>
#include <QMainWindow>
#include <QWidget>
#include <QVBoxLayout>
#include <QHBoxLayout>
#include <QLabel>
#include <QPushButton>
#include <QTimer>
#include <QNetworkAccessManager>
#include <QNetworkRequest>
#include <QNetworkReply>
#include <QJsonDocument>
#include <QJsonObject>
#include <QJsonArray>
#include <QJsonValue>
#include <QSet>
#include <QSystemTrayIcon>
#include <QMessageBox>
#include <QDateTime>
#include <QUrl>
#include <QWebEngineView>
#include <QWebEngineSettings>
#include <QPointer>
#include <algorithm>

static const QUrl API_URL("https://mlflfnbzmrmlyxtafbrr.supabase.co/functions/v1/ua-alert-api");
static const QUrl MAP_URL("https://ukraine-alert-map-pi.vercel.app/");

class MainWindow final : public QMainWindow {
    Q_OBJECT
public:
    MainWindow() {
        setWindowTitle(QStringLiteral("UA ALERT"));
        resize(620, 430);
        setMinimumSize(500, 360);

        auto *central = new QWidget(this);
        auto *layout = new QVBoxLayout(central);
        layout->setContentsMargins(24, 22, 24, 20);
        layout->setSpacing(14);

        auto *title = new QLabel(QStringLiteral("🇺🇦 UA ALERT"), central);
        title->setStyleSheet("font-size:27px;font-weight:700;color:#e8edf5;");
        auto *subtitle = new QLabel(QStringLiteral("Нативна програма для Windows • C++ / Qt"), central);
        subtitle->setStyleSheet("font-size:12px;color:#9aa8bb;");
        status_ = new QLabel(QStringLiteral("● Підключення до сервера…"), central);
        status_->setStyleSheet("font-size:15px;font-weight:600;color:#e8b04a;");
        info_ = new QLabel(QStringLiteral("Очікування підтвердженого офіційного знімка"), central);
        info_->setWordWrap(true);
        info_->setStyleSheet("font-size:14px;color:#d5dce7;");
        banner_ = new QLabel(central);
        banner_->setWordWrap(true);
        banner_->setStyleSheet("color:#e8b04a;");

        auto *buttons = new QHBoxLayout();
        auto *mapButton = new QPushButton(QStringLiteral("Відкрити карту в програмі"), central);
        auto *checkButton = new QPushButton(QStringLiteral("Перевірити зараз"), central);
        buttons->addWidget(mapButton);
        buttons->addWidget(checkButton);
        buttons->addStretch();

        auto *note = new QLabel(QStringLiteral("Якщо сервер недоступний або офіційний знімок застарів, програма не оголошує відбій. Завжди звіряйтеся з офіційними оповіщеннями."), central);
        note->setWordWrap(true);
        note->setStyleSheet("font-size:11px;color:#8d99aa;border-top:1px solid #354052;padding-top:12px;");

        layout->addWidget(title);
        layout->addWidget(subtitle);
        layout->addSpacing(5);
        layout->addWidget(status_);
        layout->addWidget(info_, 1);
        layout->addWidget(banner_);
        layout->addLayout(buttons);
        layout->addWidget(note);
        setCentralWidget(central);
        setStyleSheet("QMainWindow,QWidget{background:#141b26;color:#e8edf5;} QPushButton{background:#263449;border:1px solid #40516a;border-radius:8px;padding:11px 14px;font-weight:600;} QPushButton:hover{background:#32445d;}");

        network_ = new QNetworkAccessManager(this);
        pollTimer_ = new QTimer(this);
        connect(pollTimer_, &QTimer::timeout, this, &MainWindow::poll);
        connect(mapButton, &QPushButton::clicked, this, &MainWindow::openMap);
        connect(checkButton, &QPushButton::clicked, this, &MainWindow::poll);
        pollTimer_->start(pollSeconds_ * 1000);
        QTimer::singleShot(250, this, &MainWindow::poll);
        if (QSystemTrayIcon::isSystemTrayAvailable()) {
            tray_ = new QSystemTrayIcon(QIcon(), this);
            tray_->setToolTip(QStringLiteral("UA ALERT"));
            tray_->show();
        }
    }

private slots:
    void poll() {
        if (requestInFlight_) return;
        requestInFlight_ = true;
        QNetworkRequest request(API_URL);
        request.setRawHeader("Accept", "application/json");
        request.setRawHeader("Cache-Control", "no-cache");
        request.setTransferTimeout(12000);
        auto *reply = network_->get(request);
        connect(reply, &QNetworkReply::finished, this, [this, reply]() {
            requestInFlight_ = false;
            const auto networkError = reply->error();
            const QByteArray body = reply->readAll();
            const QString errorText = reply->errorString();
            reply->deleteLater();
            if (networkError != QNetworkReply::NoError) {
                setStatus(QStringLiteral("🔴 Немає зв’язку із сервером"), "#e05b61");
                info_->setText(QStringLiteral("Відсутність зв’язку не означає відбій. ") + errorText);
                return;
            }
            QJsonParseError parseError{};
            const auto document = QJsonDocument::fromJson(body, &parseError);
            if (parseError.error != QJsonParseError::NoError || !document.isObject()) {
                setStatus(QStringLiteral("🔴 Некоректна відповідь сервера"), "#e05b61");
                info_->setText(QStringLiteral("Не вдалося прочитати дані сервера."));
                return;
            }
            const QJsonObject payload = document.object();
            const QJsonObject state = payload.value("state").toObject();
            if (!payload.value("ok").toBool() || state.isEmpty()) {
                setStatus(QStringLiteral("🔴 Немає підтвердженого стану"), "#e05b61");
                info_->setText(QStringLiteral("Сервер не повернув коректний стан. Відбій не встановлюється."));
                return;
            }
            const QJsonObject config = payload.value("desktop").toObject();
            const QJsonObject source = payload.value("officialSource").toObject();
            if (config.value("enabled").isBool() && !config.value("enabled").toBool()) {
                setStatus(QStringLiteral("⏸ Програму призупинено власником"), "#e8b04a");
                info_->setText(QStringLiteral("Програма призупинена власником."));
                previous_.clear();
                hasPrevious_ = false;
            } else if (!source.value("connected").toBool()) {
                setStatus(QStringLiteral("🟠 Офіційні дані не підтверджені"), "#e8b04a");
                info_->setText(source.value("note").toString(QStringLiteral("Немає свіжого повного офіційного знімка. Це не означає відбій.")));
            } else {
                QStringList names = activeRegions(state);
                setStatus(QStringLiteral("🟢 Офіційний знімок актуальний"), "#36c782");
                info_->setText(names.isEmpty()
                    ? QStringLiteral("За останнім повним знімком активних тривог немає.")
                    : QStringLiteral("Активні тривоги: ") + names.mid(0, 20).join(QStringLiteral(", ")));
                if (!hasPrevious_) {
                    for (const auto &name : names) notify(name, true);
                } else {
                    for (const auto &name : names) if (!previous_.contains(name)) notify(name, true);
                    for (const auto &name : previous_) if (!names.contains(name)) notify(name, false);
                }
                previous_ = names;
                hasPrevious_ = true;
            }
            if (!config.isEmpty()) {
                const int requested = config.value("poll_seconds").toInt(20);
                pollSeconds_ = std::max(10, std::min(120, requested));
                pollTimer_->start(pollSeconds_ * 1000);
                banner_->setText(config.value("banner").toString());
            }
        });
    }

    void openMap() {
        if (mapWindow_) {
            mapWindow_->show();
            mapWindow_->raise();
            mapWindow_->activateWindow();
            return;
        }
        auto *window = new QMainWindow(this);
        window->setAttribute(Qt::WA_DeleteOnClose);
        window->setWindowTitle(QStringLiteral("UA ALERT — Карта тривог"));
        window->resize(1360, 860);
        auto *view = new QWebEngineView(window);
        view->settings()->setAttribute(QWebEngineSettings::JavascriptEnabled, true);
        view->settings()->setAttribute(QWebEngineSettings::LocalStorageEnabled, true);
        view->load(MAP_URL);
        window->setCentralWidget(view);
        mapWindow_ = window;
        connect(window, &QObject::destroyed, this, [this]() { mapWindow_ = nullptr; });
        window->show();
    }

private:
    static QStringList activeRegions(const QJsonObject &state) {
        QSet<QString> names;
        const QJsonObject regions = state.value("regions").toObject();
        for (auto it = regions.begin(); it != regions.end(); ++it) {
            const QJsonValue value = it.value();
            bool active = !value.isNull() && !(value.isBool() && !value.toBool());
            if (value.isString()) {
                const QString s = value.toString().toLower();
                if (s == "clear" || s == "inactive" || s.isEmpty()) active = false;
            }
            if (value.isObject() && value.toObject().value("status").toString().toLower() == "clear") active = false;
            if (active) names.insert(it.key());
        }
        QJsonArray cities = state.value("cityAlerts").toArray();
        if (cities.isEmpty()) cities = state.value("city_alerts").toArray();
        for (const auto &entry : cities) {
            if (!entry.isObject()) continue;
            const auto item = entry.toObject();
            const QString status = item.value("status").toString().toLower();
            if (status.isEmpty() || status == "clear" || status == "inactive") continue;
            const QString name = item.value("city").toString(item.value("oblast").toString(item.value("name").toString(QStringLiteral("Населений пункт"))));
            names.insert(name);
        }
        QStringList result = names.values();
        std::sort(result.begin(), result.end());
        return result;
    }

    void notify(const QString &name, bool alarm) {
        QApplication::beep();
        const QString title = alarm ? QStringLiteral("ПОВІТРЯНА ТРИВОГА") : QStringLiteral("ВІДБІЙ");
        const QString message = alarm ? QStringLiteral("Повітряна тривога: ") + name : QStringLiteral("Відбій повітряної тривоги: ") + name;
        if (tray_ && tray_->isVisible()) tray_->showMessage(title, message, QSystemTrayIcon::Warning, 8000);
        else status_->setText(title + QStringLiteral(" — ") + name);
    }

    void setStatus(const QString &text, const QString &color) {
        status_->setText(text);
        status_->setStyleSheet(QStringLiteral("font-size:15px;font-weight:600;color:") + color + QStringLiteral(";"));
    }

    QLabel *status_ = nullptr;
    QLabel *info_ = nullptr;
    QLabel *banner_ = nullptr;
    QNetworkAccessManager *network_ = nullptr;
    QTimer *pollTimer_ = nullptr;
    QSystemTrayIcon *tray_ = nullptr;
    QPointer<QMainWindow> mapWindow_;
    QStringList previous_;
    int pollSeconds_ = 20;
    bool requestInFlight_ = false;
    bool hasPrevious_ = false;
};

#include "main.moc"

int main(int argc, char *argv[]) {
    QApplication app(argc, argv);
    app.setApplicationName(QStringLiteral("UA ALERT"));
    app.setOrganizationName(QStringLiteral("UA ALERT"));
    MainWindow window;
    window.show();
    return app.exec();
}
