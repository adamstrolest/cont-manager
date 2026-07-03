#include <QApplication>
#include <QWidget>
#include <QFontDatabase>
#include <qtermwidget.h>
#include <unistd.h>

extern "C" {

void terminal_init() {
    if (!QCoreApplication::instance()) {
        static int argc = 1;
        static char* argv[] = { (char*)"termbridge", nullptr };
        new QApplication(argc, argv);
    }
}

void* terminal_create(const char* container_name, void* parent_widget, const char* shell) {
    QWidget* parent = static_cast<QWidget*>(parent_widget);

    QFont fixedFont = QFontDatabase::systemFont(QFontDatabase::FixedFont);
    fixedFont.setPointSize(10);

    QTermWidget* term = new QTermWidget(0, parent);
    term->setTerminalFont(fixedFont);
    term->setColorScheme("WhiteOnBlack");
    term->setScrollBarPosition(QTermWidget::NoScrollBar);

    if (geteuid() == 0) {
        term->setShellProgram("lxc-attach");
        term->setArgs(QStringList()
            << "-n" << container_name << "--" << shell
        );
    } else {
        term->setShellProgram("pkexec");
        term->setArgs(QStringList()
            << "lxc-attach" << "-n" << container_name << "--" << shell
        );
    }
    term->startShellProgram();
    term->setFocusPolicy(Qt::StrongFocus);
    term->show();

    return (void*)term;
}

void terminal_send(void* term, const char* data, int len) {
    if (!term || !data || len <= 0) return;
    ((QTermWidget*)term)->sendText(QString::fromUtf8(data, len));
}

void terminal_close(void* term) {
    if (!term) return;
    QTermWidget* t = (QTermWidget*)term;
    t->close();
    delete t;
}

}
